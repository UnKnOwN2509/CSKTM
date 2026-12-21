import csv
import heapq
import json
import os
import random
from collections import deque


def edge_key(u, v):
    return (u, v) if u < v else (v, u)


class Packet:
    __slots__ = ("seq_num", "t_created", "path", "hop_idx", "path_label", "first_core_hop")

    def __init__(self, seq_num, t_created):
        self.seq_num = seq_num
        self.t_created = t_created
        self.path = None
        self.hop_idx = 0
        self.path_label = ""
        self.first_core_hop = ""


class Port:
    """Mô hình cổng ra Router theo hàng đợi M/M/1/k (1 đang truyền + k-1 chờ FIFO)."""

    def __init__(self, u, v, cap_bps, prop_s, k, avg_pkt_bits):
        self.u = u
        self.v = v
        self.cap_bps = cap_bps
        self.prop_s = prop_s
        self.k = k
        self.mu = cap_bps / avg_pkt_bits  # gói/giây
        self.busy = False
        self.current_pkt = None
        self.wait_queue = deque()
        self.is_up = True
        self.fail_gen = 0  # Tăng khi đứt cáp để bỏ qua sự kiện TX_DONE cũ

    @property
    def occupancy(self):
        return (1 if self.busy else 0) + len(self.wait_queue)


def dijkstra_hops(adj, active_edges, ports, src, dst, blocked_edges=None, avoid_nodes=None):
    """Tìm đường đi ngắn nhất ưu tiên (số hop, tổng trễ lan truyền)."""
    pq = [(0, 0.0, (src,))]
    visited = set()
    while pq:
        hops, prop, path = heapq.heappop(pq)
        u = path[-1]
        if u == dst:
            return list(path)
        if u in visited:
            continue
        visited.add(u)
        for v in adj.get(u, []):
            ek = edge_key(u, v)
            if not active_edges.get(ek, False):
                continue
            if blocked_edges and ek in blocked_edges:
                continue
            if avoid_nodes and v in avoid_nodes:
                continue
            if v not in visited:
                heapq.heappush(pq, (hops + 1, prop + ports[(u, v)].prop_s, path + (v,)))
    return None


def find_core_disjoint_paths(adj, active_edges, ports, src, ing, egr, dst, max_paths=4):
    """Tìm các đường không chung liên kết trong lõi (hỗ trợ cả src==ing và dst==egr)."""
    blocked = set()
    found = []
    avoid = set()
    if src != ing:
        avoid.add(src)
    if dst != egr:
        avoid.add(dst)

    for _ in range(max_paths):
        core = dijkstra_hops(
            adj, active_edges, ports, ing, egr,
            blocked_edges=blocked,
            avoid_nodes=avoid,
        )
        if not core:
            break
        full_path = ([src] if src != ing else []) + core + ([dst] if dst != egr else [])
        found.append(full_path)
        for i in range(len(core) - 1):
            blocked.add(edge_key(core[i], core[i + 1]))
    return found


class NetworkSimulator:
    def __init__(
        self,
        topo,
        algo="wcmp",
        rho=0.6,
        sim_time=6.0,
        drain_time=0.5,
        delta_t=0.01,
        alpha=1.0,
        use_path_max_queue=True,
        t_fail=None,
        control_plane_delay=0.05,
        bin_size=0.1,
        seed=42,
        log_packets_path=None,
    ):
        self.topo = topo
        self.algo = algo
        self.rho = rho
        self.sim_time = sim_time
        self.drain_time = drain_time
        self.delta_t = delta_t
        self.alpha = alpha
        self.use_path_max_queue = use_path_max_queue
        self.t_fail = t_fail
        self.control_plane_delay = control_plane_delay
        self.bin_size = bin_size
        self.log_packets_path = log_packets_path

        # Tách riêng 3 bộ sinh ngẫu nhiên (CRN) để cả 4 thuật toán nhận cùng mẫu lưu lượng
        self.rng_arr = random.Random(seed)
        self.rng_svc = random.Random(seed + 1000)
        self.rng_route = random.Random(seed + 2000)

        self.src = topo["source"]
        self.ing = topo["ingress"]
        self.egr = topo["egress"]
        self.dst = topo["dest"]
        self.avg_pkt_bits = topo["packet_size_bits"]
        self.fail_edge = tuple(topo["fail_edge"]) if topo.get("fail_edge") else None

        self.adj = {n: [] for n in topo["nodes"]}
        self.active_edges = {}
        self.ports = {}
        for e in topo["edges"]:
            u, v = e["u"], e["v"]
            cap_bps = e["cap_mbps"] * 1e6
            prop_s = e["prop_ms"] / 1000.0
            k = e["k"]
            ek = edge_key(u, v)
            self.active_edges[ek] = True
            self.adj[u].append(v)
            self.adj[v].append(u)
            self.ports[(u, v)] = Port(u, v, cap_bps, prop_s, k, self.avg_pkt_bits)
            self.ports[(v, u)] = Port(v, u, cap_bps, prop_s, k, self.avg_pkt_bits)

        self.ev_queue = []
        self.ev_seq = 0
        self.converged_after_fail = False

        # Tính tuyến ban đầu và tốc độ phục vụ tham chiếu mu_ref
        self.paths = []
        self.weights = []
        self.prev_weights = []
        self.prev_dominant = 0
        self.weight_flips = 0
        self.weight_variation = 0.0

        initial_disjoint = find_core_disjoint_paths(
            self.adj, self.active_edges, self.ports,
            self.src, self.ing, self.egr, self.dst,
        )
        self.mu_ref = sum(self.path_bottleneck_bps(p) for p in initial_disjoint) / self.avg_pkt_bits
        self.lam = self.rho * self.mu_ref

        self.update_paths()
        self.update_weights(record_flip=False)

        # Biến thống kê
        self.sent = 0
        self.received = 0
        self.dropped = 0
        self.delay_sum_ms = 0.0
        self.max_seq_recv = -1
        self.reordered_count = 0
        self.dup3_risk_count = 0
        self.bin_stats = {}
        self.timeseries_rows = []
        self.pkt_csv_file = None
        self.pkt_writer = None

    def schedule(self, t, ev_type, payload=None):
        self.ev_seq += 1
        heapq.heappush(self.ev_queue, (t, self.ev_seq, ev_type, payload))

    def path_bottleneck_bps(self, path):
        return min(self.ports[(path[i], path[i + 1])].cap_bps for i in range(len(path) - 1))

    def path_core_edges(self, path):
        """Lấy đúng các cạnh nằm giữa ingress và egress (bao gồm n0->n1, n1->n3)."""
        try:
            start = path.index(self.ing)
            end = path.index(self.egr)
        except ValueError:
            return [(path[i], path[i + 1]) for i in range(len(path) - 1)]
        if start >= end:
            return [(path[i], path[i + 1]) for i in range(len(path) - 1)]
        return [(path[i], path[i + 1]) for i in range(start, end)]

    def path_queue_metric(self, path):
        core_edges = self.path_core_edges(path)
        if not core_edges:
            return 0
        if self.use_path_max_queue:
            return max(self.ports[e].occupancy for e in core_edges)
        return self.ports[core_edges[0]].occupancy

    def update_paths(self):
        disjoint = find_core_disjoint_paths(
            self.adj, self.active_edges, self.ports,
            self.src, self.ing, self.egr, self.dst,
        )
        if not disjoint:
            self.paths = []
        elif self.algo == "dijkstra":
            self.paths = [disjoint[0]]
        elif self.algo == "ecmp":
            best_len = len(disjoint[0])
            self.paths = [p for p in disjoint if len(p) == best_len]
        else:
            self.paths = disjoint

    def update_weights(self, record_flip=True):
        if not self.paths:
            self.weights = []
            return
        if len(self.paths) == 1 or self.algo == "dijkstra":
            new_w = [1.0]
        elif self.algo == "ecmp":
            n = len(self.paths)
            new_w = [1.0 / n] * n
        elif self.algo == "wcmp":
            caps = [self.path_bottleneck_bps(p) for p in self.paths]
            s = sum(caps)
            new_w = [c / s for c in caps]
        elif self.algo == "queue_aware":
            raw = []
            for p in self.paths:
                cap_mbps = self.path_bottleneck_bps(p) / 1e6
                q = self.path_queue_metric(p)
                raw.append(cap_mbps / (1.0 + self.alpha * q))
            s = sum(raw)
            new_w = [r / s for r in raw]
        else:
            raise ValueError(f"Thuật toán không hợp lệ: {self.algo}")

        dom = new_w.index(max(new_w))
        if record_flip and len(self.prev_weights) == len(new_w):
            if dom != self.prev_dominant:
                self.weight_flips += 1
            self.weight_variation += sum(abs(a - b) for a, b in zip(new_w, self.prev_weights))
        self.prev_dominant = dom
        self.prev_weights = list(new_w)
        self.weights = new_w

    def choose_path(self):
        if not self.paths:
            return None
        r = self.rng_route.random()
        acc = 0.0
        for p, w in zip(self.paths, self.weights):
            acc += w
            if r <= acc:
                return p
        return self.paths[-1]

    def _bin(self, t):
        idx = int(t // self.bin_size)
        if idx not in self.bin_stats:
            self.bin_stats[idx] = {"sent": 0, "recv": 0, "drop": 0, "delay_sum": 0.0}
        return self.bin_stats[idx]

    def _log_packet(self, t, event, pkt, delay_ms=0.0, reordered=0, dropped=0, reason=""):
        if not self.pkt_writer:
            return
        q0 = self.path_queue_metric(self.paths[0]) if len(self.paths) > 0 else -1
        q1 = self.path_queue_metric(self.paths[1]) if len(self.paths) > 1 else -1
        w0 = round(self.weights[0], 4) if len(self.weights) > 0 else 0.0
        w1 = round(self.weights[1], 4) if len(self.weights) > 1 else 0.0
        self.pkt_writer.writerow([
            round(t, 6), self.algo, self.rho, self.delta_t, event,
            pkt.seq_num, pkt.seq_num, pkt.path_label, pkt.first_core_hop,
            round(delay_ms, 4), reordered, dropped, reason, q0, q1, w0, w1,
        ])

    def record_drop(self, t, pkt, reason):
        self.dropped += 1
        self._bin(t)["drop"] += 1
        self._log_packet(t, "DROP", pkt, dropped=1, reason=reason)

    def handle_node(self, t, node, pkt):
        if node == self.dst:
            delay_ms = (t - pkt.t_created) * 1000.0
            self.received += 1
            self.delay_sum_ms += delay_ms
            b = self._bin(t)
            b["recv"] += 1
            b["delay_sum"] += delay_ms

            reordered = 0
            if pkt.seq_num < self.max_seq_recv:
                reordered = 1
                self.reordered_count += 1
                if (self.max_seq_recv - pkt.seq_num) >= 3:
                    self.dup3_risk_count += 1
            else:
                self.max_seq_recv = pkt.seq_num

            self._log_packet(t, "RECV", pkt, delay_ms=delay_ms, reordered=reordered)
            return

        if node == self.src:
            chosen = self.choose_path()
            if not chosen:
                self.record_drop(t, pkt, "DROP_NO_ROUTE")
                return
            pkt.path = list(chosen)
            pkt.hop_idx = 0
            pkt.path_label = "->".join(chosen)
            ing_idx = chosen.index(self.ing) if self.ing in chosen else 0
            pkt.first_core_hop = chosen[ing_idx + 1] if ing_idx + 1 < len(chosen) else chosen[0]

        nxt = pkt.path[pkt.hop_idx + 1]
        port = self.ports[(node, nxt)]

        if not port.is_up:
            if not self.converged_after_fail:
                self.record_drop(t, pkt, "DROP_LINK_FAIL_TRANSIENT")
                return
            avoid = set(pkt.path[: pkt.hop_idx])
            alt = dijkstra_hops(
                self.adj, self.active_edges, self.ports, node, self.dst, avoid_nodes=avoid
            )
            if not alt:
                self.record_drop(t, pkt, "DROP_NO_ROUTE")
                return
            pkt.path = pkt.path[: pkt.hop_idx + 1] + alt[1:]
            nxt = pkt.path[pkt.hop_idx + 1]
            port = self.ports[(node, nxt)]
            if not port.is_up:
                self.record_drop(t, pkt, "DROP_NO_ROUTE")
                return

        if port.occupancy >= port.k:
            self.record_drop(t, pkt, f"DROP_BUF_FULL_{node}_{nxt}")
            return

        if not port.busy:
            port.busy = True
            port.current_pkt = pkt
            tx_time = self.rng_svc.expovariate(port.mu)
            self.schedule(t + tx_time, "TX_DONE", (port.u, port.v, port.fail_gen))
        else:
            port.wait_queue.append(pkt)

    def handle_link_fail(self, t):
        if not self.fail_edge:
            return
        u, v = self.fail_edge
        self.active_edges[edge_key(u, v)] = False
        for a, b in [(u, v), (v, u)]:
            p = self.ports[(a, b)]
            p.is_up = False
            p.fail_gen += 1
            if p.current_pkt is not None:
                self.record_drop(t, p.current_pkt, "DROP_LINK_CUT_IN_TX")
                p.current_pkt = None
            p.busy = False
            while p.wait_queue:
                qpkt = p.wait_queue.popleft()
                self.record_drop(t, qpkt, "DROP_LINK_CUT_QUEUED")

        if self.control_plane_delay <= 0.0:
            self.handle_reconverge()
        else:
            self.schedule(t + self.control_plane_delay, "RECONVERGE")

    def handle_reconverge(self):
        self.converged_after_fail = True
        self.update_paths()
        self.update_weights(record_flip=False)

    def run(self):
        if self.log_packets_path:
            self.pkt_csv_file = open(self.log_packets_path, "w", newline="", encoding="utf-8")
            self.pkt_writer = csv.writer(self.pkt_csv_file)
            self.pkt_writer.writerow([
                "time", "algo", "rho", "delta_t", "event", "pkt_id", "seq_num",
                "path", "first_core_hop", "delay_ms", "reordered", "dropped",
                "reason", "q_p0", "q_p1", "w_p0", "w_p1",
            ])

        try:
            self.schedule(self.rng_arr.expovariate(self.lam), "ARRIVAL")

            if self.algo == "queue_aware":
                self.schedule(self.delta_t, "WEIGHT_UPDATE")

            if self.t_fail is not None:
                self.schedule(self.t_fail, "LINK_FAIL")

            self.schedule(self.bin_size, "SAMPLE_BIN", 0)

            end_time = self.sim_time + self.drain_time
            while self.ev_queue:
                t, _, ev_type, payload = heapq.heappop(self.ev_queue)
                if t > end_time + 1e-9:
                    break

                if ev_type == "ARRIVAL":
                    if t <= self.sim_time:
                        pkt = Packet(self.sent, t)
                        self.sent += 1
                        self._bin(t)["sent"] += 1
                        self.handle_node(t, self.src, pkt)
                        next_t = t + self.rng_arr.expovariate(self.lam)
                        if next_t <= self.sim_time:
                            self.schedule(next_t, "ARRIVAL")

                elif ev_type == "TX_DONE":
                    u, v, gen = payload
                    port = self.ports[(u, v)]
                    if port.fail_gen != gen or not port.is_up:
                        continue
                    pkt = port.current_pkt
                    port.current_pkt = None
                    pkt.hop_idx += 1
                    self.schedule(t + port.prop_s, "ARRIVE_NODE", (v, pkt))
                    if port.wait_queue:
                        nxt_pkt = port.wait_queue.popleft()
                        port.current_pkt = nxt_pkt
                        tx_time = self.rng_svc.expovariate(port.mu)
                        self.schedule(t + tx_time, "TX_DONE", (u, v, port.fail_gen))
                    else:
                        port.busy = False

                elif ev_type == "ARRIVE_NODE":
                    node, pkt = payload
                    self.handle_node(t, node, pkt)

                elif ev_type == "WEIGHT_UPDATE":
                    self.update_weights(record_flip=True)
                    if t + self.delta_t <= self.sim_time:
                        self.schedule(t + self.delta_t, "WEIGHT_UPDATE")

                elif ev_type == "LINK_FAIL":
                    self.handle_link_fail(t)

                elif ev_type == "RECONVERGE":
                    self.handle_reconverge()

                elif ev_type == "SAMPLE_BIN":
                    idx = payload
                    b = self.bin_stats.get(idx, {"sent": 0, "recv": 0, "drop": 0, "delay_sum": 0.0})
                    avg_d = (b["delay_sum"] / b["recv"]) if b["recv"] > 0 else 0.0
                    q0 = self.path_queue_metric(self.paths[0]) if len(self.paths) > 0 else 0
                    q1 = self.path_queue_metric(self.paths[1]) if len(self.paths) > 1 else 0
                    w0 = round(self.weights[0], 4) if len(self.weights) > 0 else 0.0
                    w1 = round(self.weights[1], 4) if len(self.weights) > 1 else 0.0
                    tp_pkts = b["recv"] / self.bin_size
                    tp_mbps = (b["recv"] * self.avg_pkt_bits) / self.bin_size / 1e6
                    self.timeseries_rows.append({
                        "time_bin": round((idx + 1) * self.bin_size, 4),
                        "algo": self.algo,
                        "rho": self.rho,
                        "delta_t": self.delta_t,
                        "sent_bin": b["sent"],
                        "recv_bin": b["recv"],
                        "drop_bin": b["drop"],
                        "avg_delay_bin_ms": round(avg_d, 4),
                        "throughput_bin_pkts_s": round(tp_pkts, 2),
                        "throughput_bin_mbps": round(tp_mbps, 4),
                        "active_paths": len(self.paths),
                        "q_p0": q0,
                        "q_p1": q1,
                        "w_p0": w0,
                        "w_p1": w1,
                    })
                    next_t = (idx + 2) * self.bin_size
                    if next_t <= end_time + 1e-9:
                        self.schedule(next_t, "SAMPLE_BIN", idx + 1)
        finally:
            if self.pkt_csv_file:
                self.pkt_csv_file.close()

        in_flight = self.sent - self.received - self.dropped
        return {
            "algo": self.algo,
            "rho": self.rho,
            "delta_t": self.delta_t,
            "offered_rate_mbps": round(self.lam * self.avg_pkt_bits / 1e6, 3),
            "sent": self.sent,
            "received": self.received,
            "dropped": self.dropped,
            "in_flight": in_flight,
            "avg_delay_ms": round(self.delay_sum_ms / self.received, 4) if self.received else 0.0,
            "throughput_pkts_s": round(self.received / self.sim_time, 2),
            "throughput_mbps": round(self.received * self.avg_pkt_bits / self.sim_time / 1e6, 4),
            "loss_rate": round(self.dropped / self.sent, 5) if self.sent else 0.0,
            "reordering_rate": round(self.reordered_count / self.received, 5) if self.received else 0.0,
            "dup3_risk_rate": round(self.dup3_risk_count / self.received, 5) if self.received else 0.0,
            "weight_flips": self.weight_flips,
            "weight_variation": round(self.weight_variation, 3),
        }


def run_mm1k_sanity_check(k=20, cap_mbps=10.0, pkt_bits=8000, sim_time=20.0):
    """Đối chiếu mô phỏng đơn liên kết với công thức giải tích M/M/1/k gửi TV3."""
    topo_1link = {
        "source": "S", "ingress": "S", "egress": "D", "dest": "D",
        "packet_size_bits": pkt_bits, "fail_edge": None,
        "nodes": ["S", "D"],
        "edges": [{"u": "S", "v": "D", "cap_mbps": cap_mbps, "prop_ms": 0.0, "k": k}],
    }
    mu = (cap_mbps * 1e6) / pkt_bits
    rows = []
    print("\n=== SANITY CHECK M/M/1/k (gửi TV3 đối chiếu) ===")
    print(f"{'rho':>4} | {'PB_sim':>8} {'PB_lt':>8} | {'T_sim(ms)':>9} {'T_lt(ms)':>9} | {'Sai_so_T(%)':>11}")
    for rho in [0.2, 0.4, 0.6, 0.8]:
        sim = NetworkSimulator(topo_1link, algo="dijkstra", rho=rho, sim_time=sim_time, drain_time=0.5, seed=42)
        res = sim.run()
        lam = rho * mu
        if abs(rho - 1.0) < 1e-9:
            pk = 1.0 / (k + 1)
            n_avg = k / 2.0
        else:
            p0 = (1.0 - rho) / (1.0 - rho ** (k + 1))
            pk = p0 * (rho ** k)
            n_avg = rho / (1.0 - rho) - (k + 1) * (rho ** (k + 1)) / (1.0 - rho ** (k + 1))
        t_lt_ms = (n_avg / (lam * (1.0 - pk))) * 1000.0
        err_t = abs(res["avg_delay_ms"] - t_lt_ms) / t_lt_ms * 100.0 if t_lt_ms > 0 else 0.0
        print(f"{rho:4.1f} | {res['loss_rate']:8.5f} {pk:8.5f} | {res['avg_delay_ms']:9.3f} {t_lt_ms:9.3f} | {err_t:10.2f}%")
        rows.append({
            "rho": rho, "pb_sim": res["loss_rate"], "pb_theory": round(pk, 6),
            "t_sim_ms": res["avg_delay_ms"], "t_theory_ms": round(t_lt_ms, 4),
            "t_err_pct": round(err_t, 2),
        })
    return rows


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    topo_path = os.path.join(base_dir, "topology.json")
    out_dir = os.path.join(base_dir, "outputs")
    os.makedirs(out_dir, exist_ok=True)

    with open(topo_path, "r", encoding="utf-8") as f:
        topo = json.load(f)

    t_fail_s = topo.get("t_fail_s", 10.0)
    sim_time_fail_s = topo.get("sim_time_fail_s", 22.0)

    algos = ["dijkstra", "ecmp", "wcmp", "queue_aware"]
    rhos = [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2]

    # 1) Quét tải rho in [0.2, 1.2] (2.4 - 14.4 Mbps với nền 12 Mbps)
    summary_rows = []
    for algo in algos:
        for rho in rhos:
            sim = NetworkSimulator(
                topo, algo=algo, rho=rho, sim_time=6.0, drain_time=0.5,
                delta_t=0.01, alpha=1.0, seed=42,
            )
            summary_rows.append(sim.run())
    write_csv(os.path.join(out_dir, "metrics_summary.csv"), summary_rows)

    # 2) Kịch bản cắt liên kết n1-n3 tại t = 10.0s (tổng 22.0s đồng bộ timeline TV1)
    fail_rows = []
    for algo in algos:
        sim = NetworkSimulator(
            topo, algo=algo, rho=0.65, sim_time=sim_time_fail_s, drain_time=0.5,
            delta_t=0.01, alpha=1.0, t_fail=t_fail_s, control_plane_delay=0.05,
            bin_size=0.1, seed=42,
        )
        sim.run()
        fail_rows.extend(sim.timeseries_rows)
    write_csv(os.path.join(out_dir, "timeseries_fail.csv"), fail_rows)

    # 3) Quét độ nhạy chu kỳ cập nhật delta_t (tái hiện route flapping)
    delta_ts = [0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5]
    dt_rows = []
    for dt in delta_ts:
        sim = NetworkSimulator(
            topo, algo="queue_aware", rho=0.95, sim_time=6.0, drain_time=0.5,
            delta_t=dt, alpha=1.0, seed=42,
        )
        dt_rows.append(sim.run())
    write_csv(os.path.join(out_dir, "delta_t_sweep.csv"), dt_rows)

    # 4) Xuất mẫu log chi tiết từng gói (soi thứ tự gói / reordering)
    sample_sim = NetworkSimulator(
        topo, algo="wcmp", rho=0.7, sim_time=0.5, drain_time=0.2,
        seed=42, log_packets_path=os.path.join(out_dir, "sample_packets_log.csv"),
    )
    sample_sim.run()

    # 5) Sanity check M/M/1/k gửi TV3
    sanity_rows = run_mm1k_sanity_check()
    write_csv(os.path.join(out_dir, "sanity_check_mm1k.csv"), sanity_rows)

    print(f"\nTopology: {topo['name']} ({len(topo['nodes'])} nodes, fail={topo['fail_edge']} @ {t_fail_s}s)")
    print(f"Đã xuất xong 5 file CSV vào: {out_dir}")
    print("  - metrics_summary.csv      -> Quét tải 2.4–14.4 Mbps (trễ, loss, throughput)")
    print("  - timeseries_fail.csv      -> Đứt n1-n3 tại t=10.0s (cửa sổ 0.1s, tổng 22s)")
    print("  - delta_t_sweep.csv        -> Route flapping theo delta_t")
    print("  - sanity_check_mm1k.csv    -> Đối chiếu lý thuyết M/M/1/k gửi TV3")
    print("  - sample_packets_log.csv   -> Log gói chi tiết kiểm tra seq_num / reordering")


if __name__ == "__main__":
    main()