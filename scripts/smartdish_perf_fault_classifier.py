def classify(graph_ok, scan_age_s, odom_age_s, scan_limit_s, odom_limit_s):
    return {"graph_failed": not graph_ok, "scan_stale": scan_age_s > scan_limit_s, "odom_stale": odom_age_s > odom_limit_s}
