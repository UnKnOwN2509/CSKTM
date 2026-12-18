// ns-3.47 baseline simulation for CSKTM (TV1 - Thanh)
// Topology: Two asymmetric parallel paths n0-n1-n3 (2 ms/hop) and n0-n2-n3 (8 ms/hop),
// followed by access link n3-n4 (1 ms).
// Derived directly from Lab a Duc's routing_lab.cc, preserving 100% flag compatibility.

#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/network-module.h"
#include "ns3/point-to-point-module.h"
#include <fstream>
#include <iomanip>
#include <iostream>
#include <string>

using namespace ns3;

static void
FailAndRecompute(Ptr<Ipv4> a, uint32_t ia, Ptr<Ipv4> b, uint32_t ib)
{
    a->SetDown(ia);
    b->SetDown(ib);
    Ipv4GlobalRoutingHelper::RecomputeRoutingTables();
}

static void
Sample(Ptr<PacketSink> sink, std::ofstream* out, uint64_t previous, double interval)
{
    uint64_t now = sink->GetTotalRx();
    double goodputMbps = static_cast<double>(now - previous) * 8.0 / (interval * 1e6);
    *out << std::fixed << std::setprecision(4)
         << Simulator::Now().GetSeconds() << ',' << goodputMbps << '\n';
    if (Simulator::Now().GetSeconds() + interval <= 22.0 + 1e-6)
    {
        Simulator::Schedule(Seconds(interval), &Sample, sink, out, now, interval);
    }
}

int
main(int argc, char* argv[])
{
    bool fail = true;
    uint32_t lowerCost = 3;
    uint32_t upperCost = 1;
    bool ecmp = false;
    double sampleInterval = 1.0;
    std::string prefix = "route";
    bool pcap = false;

    CommandLine cmd(__FILE__);
    cmd.AddValue("fail", "Fail upper link n1-n3 at 10 s", fail);
    cmd.AddValue("lowerCost", "Metric per lower link (n0-n2, n2-n3), 1..65535", lowerCost);
    cmd.AddValue("upperCost", "Metric per upper link (n0-n1, n1-n3), 1..65535", upperCost);
    cmd.AddValue("ecmp", "Enable RandomEcmpRouting across equal-cost paths", ecmp);
    cmd.AddValue("sampleInterval", "Goodput sampling interval in seconds (0..10]", sampleInterval);
    cmd.AddValue("prefix", "Output file path prefix", prefix);
    cmd.AddValue("pcap", "Enable PCAP packet capture", pcap);
    // [TV2 EXTENSION HOOK]: Add --transport (udp/tcp), --rate, --queue, and --run CLI options here.
    cmd.Parse(argc, argv);

    NS_ABORT_MSG_IF(lowerCost < 1 || lowerCost > 65535, "Invalid lowerCost metric");
    NS_ABORT_MSG_IF(upperCost < 1 || upperCost > 65535, "Invalid upperCost metric");
    NS_ABORT_MSG_IF(sampleInterval <= 0.0 || sampleInterval > 10.0, "Invalid sampleInterval");

    // Configure ECMP before installing InternetStack so Ipv4GlobalRouting reads the default.
    Config::SetDefault("ns3::Ipv4GlobalRouting::RandomEcmpRouting", BooleanValue(ecmp));

    NodeContainer n;
    n.Create(5);
    InternetStackHelper internet;
    internet.Install(n);

    PointToPointHelper p;
    p.SetDeviceAttribute("DataRate", StringValue("10Mbps"));
    // [TV2 EXTENSION HOOK]: Configure DropTailQueue MaxSize via --queue and uninstall root qdisc if needed.
    p.SetChannelAttribute("Delay", StringValue("2ms"));
    auto d01 = p.Install(n.Get(0), n.Get(1));
    auto d13 = p.Install(n.Get(1), n.Get(3));

    p.SetChannelAttribute("Delay", StringValue("8ms"));
    auto d02 = p.Install(n.Get(0), n.Get(2));
    auto d23 = p.Install(n.Get(2), n.Get(3));

    p.SetChannelAttribute("Delay", StringValue("1ms"));
    auto d34 = p.Install(n.Get(3), n.Get(4));

    Ipv4AddressHelper a;
    a.SetBase("10.2.1.0", "255.255.255.0");
    a.Assign(d01);
    a.SetBase("10.2.2.0", "255.255.255.0");
    a.Assign(d13);
    a.SetBase("10.2.3.0", "255.255.255.0");
    a.Assign(d02);
    a.SetBase("10.2.4.0", "255.255.255.0");
    a.Assign(d23);
    a.SetBase("10.2.5.0", "255.255.255.0");
    auto i34 = a.Assign(d34);

    auto metric = [](NetDeviceContainer devices, uint16_t value) {
        for (uint32_t k = 0; k < devices.GetN(); ++k)
        {
            auto dev = devices.Get(k);
            auto ip = dev->GetNode()->GetObject<Ipv4>();
            ip->SetMetric(ip->GetInterfaceForDevice(dev), value);
        }
    };
    metric(d01, static_cast<uint16_t>(upperCost));
    metric(d13, static_cast<uint16_t>(upperCost));
    metric(d02, static_cast<uint16_t>(lowerCost));
    metric(d23, static_cast<uint16_t>(lowerCost));
    metric(d34, 1);

    // Receiver address belongs to a separate access link that remains up.
    auto destIp = n.Get(3)->GetObject<Ipv4>();
    Ipv4Address target = i34.GetAddress(1);
    Ipv4GlobalRoutingHelper::PopulateRoutingTables();

    Ipv4GlobalRoutingHelper routing;
    auto routes = Create<OutputStreamWrapper>(prefix + "-tables.txt", std::ios::out);
    routing.PrintRoutingTableAllAt(Seconds(2), routes);
    routing.PrintRoutingTableAllAt(Seconds(11), routes);

    if (fail)
    {
        auto ip1 = n.Get(1)->GetObject<Ipv4>();
        uint32_t if1 = ip1->GetInterfaceForDevice(d13.Get(0));
        uint32_t if3 = destIp->GetInterfaceForDevice(d13.Get(1));
        Simulator::Schedule(Seconds(10), &FailAndRecompute, ip1, if1, destIp, if3);
    }

    // [TV2 EXTENSION HOOK]: Switch socket factory and sender helper between UDP (OnOffHelper) and TCP (BulkSendHelper),
    // and parameterize offered DataRate via --rate.
    PacketSinkHelper sink("ns3::UdpSocketFactory",
                          InetSocketAddress(Ipv4Address::GetAny(), 9000));
    auto receiver = sink.Install(n.Get(4));
    receiver.Start(Seconds(0));

    OnOffHelper source("ns3::UdpSocketFactory", InetSocketAddress(target, 9000));
    source.SetConstantRate(DataRate("1Mbps"), 1000);
    auto sender = source.Install(n.Get(0));
    sender.Start(Seconds(1));
    sender.Stop(Seconds(21));

    std::ofstream goodput(prefix + "-goodput.csv");
    NS_ABORT_MSG_IF(!goodput.is_open(), "Cannot open goodput CSV output file");
    goodput << "time_s,goodput_Mbps\n";

    auto sinkApp = DynamicCast<PacketSink>(receiver.Get(0));
    Simulator::Schedule(Seconds(sampleInterval), &Sample, sinkApp, &goodput, uint64_t(0), sampleInterval);

    if (pcap)
    {
        p.EnablePcapAll(prefix);
    }

    // [TV2 EXTENSION HOOK]: Install FlowMonitorHelper and attach queue drop / cwnd traces here.
    Simulator::Stop(Seconds(23));
    Simulator::Run();

    uint64_t totalRxBytes = sinkApp->GetTotalRx();
    std::cout << "SUMMARY,prefix=" << prefix
              << ",upperCost=" << upperCost
              << ",lowerCost=" << lowerCost
              << ",ecmp=" << (ecmp ? "true" : "false")
              << ",fail=" << (fail ? "true" : "false")
              << ",sampleInterval=" << sampleInterval
              << ",totalRxBytes=" << totalRxBytes << '\n';

    Simulator::Destroy();
    return 0;
}
