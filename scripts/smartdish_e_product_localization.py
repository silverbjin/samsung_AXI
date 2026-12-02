"""E-only AMCL surface map candidate. No planning/safety-map mutation."""
import numpy as np
from scipy.ndimage import binary_erosion
FILLED_SHA="f796cd4571f032c493c750b8ccff1f13ddb480210b8cfec963ef5c50c041e15b"
SURFACE_SHA="67b40b1cbdb2eba004c8374676bb3f9cfb255d88b9be3809cd5c5f2cb8f7fc21"
def surface_grid(filled):
    # AMCL likelihood field measures distance to occupied cells; deep solid
    # interior is not a sensor-visible surface. Keep interior UNKNOWN, never FREE.
    a=np.asarray(filled)
    if a.ndim!=2 or not set(np.unique(a)).issubset({0,205,254}):raise ValueError("LOCALIZATION_GRID")
    occupied=a==0
    interior=occupied&binary_erosion(occupied)
    result=a.copy();result[interior]=205
    return result


SENSOR_POLICY="E_SURFACE_LIKELIHOOD_FIELD_PROB_008_V1"
def tune_sensor_model(config):
    """Only E's simulation-specific sensor likelihood candidate.
    No changes to map, motion model, TF, beam rejection, or safety limits.
    """
    p=config["amcl"]["ros__parameters"]
    baseline={"laser_model_type":"likelihood_field","sigma_hit":.045,"do_beamskip":False,
              "max_beams":120,"z_hit":.90,"z_rand":.10,"laser_max_range":3.5}
    if any(p.get(k)!=v for k,v in baseline.items()):
        raise RuntimeError("E_AMCL_SENSOR_BASELINE_DRIFT")
    p.update(laser_model_type="likelihood_field_prob",sigma_hit=.08)
    return dict(policy=SENSOR_POLICY,baseline=baseline,expected={k:p[k] for k in baseline})
