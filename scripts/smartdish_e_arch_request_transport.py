"""CI operator transport gate; never authorizes motion or replaces D admission."""
from collections import Counter
D="smartdish_mission_manager"
A="smartdish_navigation_adapter"
RECORDER="smartdish_e_arch_shadow_recorder"
def evaluate_endpoints(rows,matched,*,require_shadow=False):
    required=(D,A,RECORDER) if require_shadow else (D,)
    counts=Counter(e["name"] for e in rows if e["namespace"]=="/")
    compatible=all(e["type"]=="std_msgs/msg/String" and e["reliable"] and e["volatile"] for e in rows)
    missing=[n for n in required if counts[n]!=1]
    return dict(ready=not missing and compatible and matched==len(rows),matched=matched,
        endpoints=rows,intended_count=counts[D],required_nodes=list(required),
        required_counts={n:counts[n] for n in required},missing_or_duplicate_required=missing,
        scope="DDS_DISCOVERY_NOT_DELIVERY_OR_MOTION_AUTHORITY")
def snapshot(node,pub,*,require_shadow=False):
    from rclpy.qos import ReliabilityPolicy,DurabilityPolicy
    eps=node.get_subscriptions_info_by_topic("/collection/request")
    rows=[dict(name=e.node_name,namespace=e.node_namespace,type=e.topic_type,
        reliable=e.qos_profile.reliability==ReliabilityPolicy.RELIABLE,
        volatile=e.qos_profile.durability==DurabilityPolicy.VOLATILE) for e in eps]
    return evaluate_endpoints(rows,pub.get_subscription_count(),require_shadow=require_shadow)
