"""Named SentinelX delegated OFF simulation profiles. No new control path."""
PROFILE_FLAG="SMARTDISH_E_SENTINELX_OFF_PROFILE"
D="RTF07_D"
QW="QW03_05_NATIVE"
MVP="MVP_ECM_DIAG"
MVP_INTEGRATED="MVP_LIGHT_INTEGRATED"
def profile(env):
    p=env.get(PROFILE_FLAG,D)
    if p in (MVP,MVP_INTEGRATED):
        from smartdish_mvp_owner_ecm_diag import selected,delegated
        if not selected(env) or not delegated(env):raise RuntimeError("E_SENTINELX_OFF_PROFILE")
        return p
    if p not in (D,QW):raise RuntimeError("E_SENTINELX_OFF_PROFILE")
    if any(env.get(k)!="1" for k in ("SMARTDISH_E_RTF80_OWNER_NATIVE_RECORDER","SMARTDISH_E_RTF05_OFFLINE_TF","SMARTDISH_E_RTF06_TF_INGRESS","SMARTDISH_E_RTF07_PASSIVE_RVIZ")):
        raise RuntimeError("E_SENTINELX_OFF_FLAGS")
    if env.get("SMARTDISH_E_RTF80_OWNER_NATIVE_CONTACT","0")!=("1" if p==QW else "0"):
        raise RuntimeError("E_SENTINELX_OFF_CONTACT_PROFILE")
    if p==QW and env.get("SMARTDISH_E_QW02_RVIZ_FPS")!="10":
        raise RuntimeError("E_SENTINELX_OFF_FPS")
    return p
