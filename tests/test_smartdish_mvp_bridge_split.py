import unittest,sys,pathlib,copy
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
from smartdish_mvp_bridge_split import *
class SplitTests(unittest.TestCase):
    def rows(self):
        c=[dict(ros_topic_name=x,gz_topic_name=x,ros_type_name="ros_gz_interfaces/msg/Contacts",gz_type_name="gz.msgs.Contacts",direction="GZ_TO_ROS") for x in sorted(CONTACTS)]
        v=[dict(ros_topic_name=x,direction="GZ_TO_ROS") for x in sorted(CORE_REQUIRED)]+[dict(ros_topic_name="/other"+str(i),direction="GZ_TO_ROS") for i in range(10)]+[dict(ros_topic_name=x,direction="ROS_TO_GZ") for x in sorted(COMMANDS)]
        next(x for x in v if x["ros_topic_name"]=="/odom")["publisher_queue"]=64
        return v+c
    def test_exact(self):
        a=self.rows();o=copy.deepcopy(a);c,d=partition(a)
        self.assertEqual((len(c),len(d)),(18,28));self.assertEqual(a,o)
        self.assertEqual({x["ros_topic_name"] for x in c if x["direction"]=="ROS_TO_GZ"},COMMANDS)
    def test_rx_only(self):
        r=[x for x in self.rows() if x["direction"]=="GZ_TO_ROS"];self.assertEqual(tuple(map(len,partition(r,rx_only=True))),(16,28))
    def test_reject(self):
        for fn in (lambda x:x.pop(),lambda x:x.append(x[0]),lambda x:x[-1].update(direction="ROS_TO_GZ"),lambda x:next(q for q in x if q["ros_topic_name"]=="/odom").update(publisher_queue=10)):
            a=self.rows();fn(a)
            with self.assertRaises(ValueError):partition(a)
if __name__=="__main__":unittest.main()
