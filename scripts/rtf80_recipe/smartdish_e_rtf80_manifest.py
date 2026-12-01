"""RTF04 full-product manifest to isolated native recorder fixture contract.
No product topic subscription, motion or acceptance authority."""
import re
from smartdish_e_arch_session_shadow import manifest
def need(ok,code):
    if not ok:raise ValueError(code)
def compile_fixture(rows):
    need(isinstance(rows,list) and len(rows)==51,"RTF51_COUNT")
    need(all(isinstance(x,dict) and set(x)=={"topic","type","qos","required"} and type(x["required"]) is bool for x in rows),"RTF51_SCHEMA")
    names=[x["topic"] for x in rows]
    need(all(isinstance(n,str) for n in names) and len(set(names))==51,"RTF51_DUPLICATE")
    contacts=[n for n in names if re.fullmatch(r"/smartdish/a04/contact/c[0-9]{3}",n)]
    need(len(contacts)==28,"RTF51_CONTACT_COUNT")
    expected=manifest(dict.fromkeys(contacts,{}),False)
    need({x["topic"]:x for x in rows}=={x["topic"]:x for x in expected},"RTF51_PRODUCT_CONTRACT")
    return [dict(original=x["topic"],topic="/rtf80_spool_fixture/t"+str(i),type=x["type"],qos=x["qos"],required=x["required"]) for i,x in enumerate(expected)]
def argv(rows):
    return [v for x in compile_fixture(rows) for v in (x["topic"],x["type"],x["qos"])]
