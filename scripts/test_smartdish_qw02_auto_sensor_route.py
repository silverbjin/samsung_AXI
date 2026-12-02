import unittest
from smartdish_qw02_auto_sensor_route import route
def row(arm,clean,admitted=True):return dict(arm=arm,clean=clean,admitted=admitted)
class RouteTests(unittest.TestCase):
 def test_camera(self):
  h=[];self.assertEqual(route(h),"CAMERAS_OFF")
  h.append(row("CAMERAS_OFF",True));self.assertEqual(route(h),"CAMERA_ONLY_OFF")
  h.append(row("CAMERA_ONLY_OFF",False));self.assertEqual(route(h),"TRAY_RGB_ONLY_OFF")
  h.append(row("TRAY_RGB_ONLY_OFF",True));self.assertEqual(route(h),"REVIEW_CAMERA_CONTRAST")
 def test_render(self):
  h=[row("CAMERAS_OFF",False)];self.assertEqual(route(h),"RENDER_SENSORS_OFF")
  h.append(row("RENDER_SENSORS_OFF",True));self.assertEqual(route(h),"LIDAR_ONLY_OFF")
  h.append(row("LIDAR_ONLY_OFF",False));self.assertEqual(route(h),"REVIEW_RENDER_CONTRAST")
 def test_non_render(self):
  self.assertEqual(route([row("CAMERAS_OFF",False),row("RENDER_SENSORS_OFF",False)]),"REVIEW_NON_RENDER_CRASH")
 def test_hold(self):
  self.assertEqual(route([row("CAMERAS_OFF",False,False)]),"HOLD_ADMISSION")
if __name__=="__main__":unittest.main()
