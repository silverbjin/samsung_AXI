import pathlib,subprocess,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SRC=r'''
#include "i3_diagnostic_qos.hpp"
#include <cassert>
#include <stdexcept>
using namespace mvp_i3;
int main(){
 assert(diagnostic_depth("", "231",false,0)==5);
 assert(diagnostic_depth("", "100",true,0)==5);
 assert(diagnostic_depth("16","231",false,0)==16);
 for(auto domain:{"100","232"}){try{diagnostic_depth("16",domain,false,0);return 1;}catch(const std::runtime_error&){}}
 try{diagnostic_depth("16","231",true,0);return 2;}catch(const std::runtime_error&){}
 try{diagnostic_depth("16","231",false,1);return 3;}catch(const std::runtime_error&){}
 try{diagnostic_depth("32","231",false,0);return 4;}catch(const std::runtime_error&){}
 assert(diagnostic_topic("/p4_contract/mvp_i3/clock"));
 assert(!diagnostic_topic("/p4_contract/route_fault/clock"));
 assert(!diagnostic_topic("/clock"));
}
'''
class Tests(unittest.TestCase):
    def test_scope_and_depth(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td);(p/"test.cpp").write_text(SRC)
            subprocess.run(["g++","-std=c++17","-Wall","-Wextra","-Werror","-I",str(ROOT/"scripts/p4_native_sensor_contact"),str(p/"test.cpp"),"-o",str(p/"test")],check=True)
            subprocess.run([str(p/"test")],check=True)
if __name__=="__main__":unittest.main()
