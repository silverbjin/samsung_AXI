"""Optional normal-contact serialization reduction; no safety authority."""
from collections import Counter

NORMAL=frozenset(("GROUND_SUPPORT","TRAY_DISH","DISH_DISH","ROBOT_INTERNAL","ENVIRONMENT_OTHER"))

class ContactDetail:
    def __init__(self,full=True):
        if type(full) is not bool:
            raise ValueError("CONTACT_DETAIL_FLAG_TYPE")
        self.full=full
        self.counts=Counter()

    def retain(self,phase,topic,category,stamp_ns):
        # Original category/health/fault checks are in Witness. Do not filter
        # callbacks or hide invalid headers, unknown categories or fault rows.
        if self.full:
            return True
        if category not in NORMAL or type(stamp_ns) is not int or stamp_ns<=0:
            return True
        self.counts[(phase,topic,category)]+=1
        return False

    def summary(self):
        return dict(scope="NORMAL_DETAIL_AGGREGATED_NOT_FULL_QA",
                    omitted_normal_rows=sum(self.counts.values()),
                    counts=[dict(phase=p,topic=t,category=c,count=n)
                            for (p,t,c),n in sorted(self.counts.items())],
                    contact_absence_proven=False,product_acceptance=False)
