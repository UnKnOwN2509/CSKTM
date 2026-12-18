// ns-3.47. Two paths n0-n1-n3 and n0-n2-n3, followed by n3-n4.
#include "ns3/applications-module.h"
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/network-module.h"
#include "ns3/point-to-point-module.h"
#include <fstream>
#include <iostream>
using namespace ns3;

static void FailAndRecompute(Ptr<Ipv4> a, uint32_t ia, Ptr<Ipv4> b, uint32_t ib)
{
    a->SetDown(ia); b->SetDown(ib);
    Ipv4GlobalRoutingHelper::RecomputeRoutingTables();
}
static void Sample(Ptr<PacketSink> sink, std::ofstream* out, uint64_t previous)
{
    uint64_t now = sink->GetTotalRx();
    *out << Simulator::Now().GetSeconds() << ',' << (now - previous)*8.0/1e6 << '\n';
    if (Simulator::Now() < Seconds(22))
        Simulator::Schedule(Seconds(1), &Sample, sink, out, now);
}
int main(int argc, char* argv[])
{
    bool fail = true;
    uint32_t lowerCost = 3;
    std::string prefix = "route";
    CommandLine cmd(__FILE__);
    cmd.AddValue("fail", "Fail upper link at 10 s", fail);
    cmd.AddValue("lowerCost", "Metric per lower link, 1..65535", lowerCost);
    cmd.AddValue("prefix", "Output prefix", prefix);
    cmd.Parse(argc, argv);
    NS_ABORT_MSG_IF(lowerCost < 1 || lowerCost > 65535, "Invalid metric");
    NodeContainer n; n.Create(5);
    InternetStackHelper internet; internet.Install(n);
    PointToPointHelper p;
    p.SetDeviceAttribute("DataRate", StringValue("10Mbps"));
    p.SetChannelAttribute("Delay", StringValue("2ms"));
    auto d01 = p.Install(n.Get(0), n.Get(1));
    auto d13 = p.Install(n.Get(1), n.Get(3));
    p.SetChannelAttribute("Delay", StringValue("8ms"));
    auto d02 = p.Install(n.Get(0), n.Get(2));
    auto d23 = p.Install(n.Get(2), n.Get(3));
    p.SetChannelAttribute("Delay", StringValue("1ms"));
    auto d34 = p.Install(n.Get(3), n.Get(4));
    Ipv4AddressHelper a;
    a.SetBase("10.2.1.0", "255.255.255.0"); a.Assign(d01);
    a.SetBase("10.2.2.0", "255.255.255.0"); a.Assign(d13);
    a.SetBase("10.2.3.0", "255.255.255.0"); a.Assign(d02);
    a.SetBase("10.2.4.0", "255.255.255.0"); a.Assign(d23);
    a.SetBase("10.2.5.0", "255.255.255.0"); auto i34 = a.Assign(d34);
    auto metric = [](NetDeviceContainer devices, uint16_t value) {
        for (uint32_t k = 0; k < devices.GetN(); ++k) {
            auto dev = devices.Get(k);
            auto ip = dev->GetNode()->GetObject<Ipv4>();
            ip->SetMetric(ip->GetInterfaceForDevice(dev), value);
        }
    };
    metric(d01, 1); metric(d13, 1);
    metric(d02, lowerCost); metric(d23, lowerCost);
    metric(d34, 1);
    // Receiver address belongs to a separate access link that remains up.
    auto destIp = n.Get(3)->GetObject<Ipv4>();
    Ipv4Address target = i34.GetAddress(1);
    Ipv4GlobalRoutingHelper::PopulateRoutingTables();
    Ipv4GlobalRoutingHelper routing;
    auto routes = Create<OutputStreamWrapper>(prefix + "-tables.txt", std::ios::out);
    routing.PrintRoutingTableAllAt(Seconds(2), routes);
    routing.PrintRoutingTableAllAt(Seconds(11), routes);
    if (fail) {
        auto ip1 = n.Get(1)->GetObject<Ipv4>();
        uint32_t if1 = ip1->GetInterfaceForDevice(d13.Get(0));
        uint32_t if3 = destIp->GetInterfaceForDevice(d13.Get(1));
        Simulator::Schedule(Seconds(10), &FailAndRecompute, ip1, if1, destIp, if3);
    }
    PacketSinkHelper sink("ns3::UdpSocketFactory",
        InetSocketAddress(Ipv4Address::GetAny(), 9000));
    auto receiver = sink.Install(n.Get(4)); receiver.Start(Seconds(0));
    OnOffHelper source("ns3::UdpSocketFactory", InetSocketAddress(target, 9000));
    source.SetConstantRate(DataRate("1Mbps"), 1000);
    auto sender = source.Install(n.Get(0));
    sender.Start(Seconds(1)); sender.Stop(Seconds(21));
    std::ofstream goodput(prefix + "-goodput.csv");
    goodput << "time_s,goodput_Mbps\n";
    Simulator::Schedule(Seconds(1), &Sample,
        DynamicCast<PacketSink>(receiver.Get(0)), &goodput, uint64_t(0));
    p.EnablePcapAll(prefix);
    Simulator::Stop(Seconds(23)); Simulator::Run(); Simulator::Destroy();
}
