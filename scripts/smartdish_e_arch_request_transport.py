"""CI operator transport gate; never authorizes motion or replaces D admission."""
def snapshot(node, pub):
    from rclpy.qos import ReliabilityPolicy, DurabilityPolicy
    eps = node.get_subscriptions_info_by_topic("/collection/request")
    rows = [dict(name=e.node_name, namespace=e.node_namespace, type=e.topic_type,
        reliable=e.qos_profile.reliability == ReliabilityPolicy.RELIABLE,
        volatile=e.qos_profile.durability == DurabilityPolicy.VOLATILE) for e in eps]
    matched = pub.get_subscription_count()
    intended = [e for e in rows if e["name"] == "smartdish_mission_manager" and e["namespace"] == "/"]
    compatible = all(e["type"] == "std_msgs/msg/String" and e["reliable"] and e["volatile"] for e in rows)
    return dict(ready=len(intended)==1 and compatible and matched==len(rows),
        matched=matched, endpoints=rows, intended_count=len(intended),
        scope="DDS_DISCOVERY_NOT_DELIVERY_OR_MOTION_AUTHORITY")
