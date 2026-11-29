"""C183: read-only inventory; readiness is not permission to deliver."""
import json
import re
import time
from .d1_http_runner import CloudflareD1HTTPRunner
from .d1_universal_ready import UniversalD1ReadyState
from .editorial_cadence import draft_window_status
from .editorial_scope_validation import is_route_in_active_scope
from .routing import sites
from .site_request_queue import VERIFIER_PROFILES, load_requests

SKU = re.compile(r"shopee:[0-9]+:[0-9]+\Z")

def report(*, query, routes, profiles, regular, pilots, now_epoch):
    state = UniversalD1ReadyState(query)
    rows=[]
    for key, route in sorted(routes.items()):
        if not is_route_in_active_scope(route):
            continue
        policy=profiles.get(key)
        tenant={"site_key":key,"campaign":route["campaign"]}
        jobs=query("""SELECT product_key,status,COUNT(*) AS n FROM v31_ready_jobs
            WHERE site_key=? AND campaign=? GROUP BY product_key,status""",
            (key,route["campaign"]))
        if not isinstance(jobs,list) or any(not isinstance(x,dict) or
                not isinstance(x.get("product_key"),str) or not SKU.fullmatch(x["product_key"]) or
                not isinstance(x.get("status"),str) or type(x.get("n")) is not int or x["n"]<1
                for x in jobs):
            raise ValueError("cadence_inventory_untrusted")
        used={x["product_key"] for x in jobs if x["status"]=="USED"}
        occupied={x["product_key"] for x in jobs}
        static=set(policy.get("offers",{})) if policy else set()
        if any(not isinstance(s,str) or not SKU.fullmatch(s) for s in static):
            raise ValueError("cadence_profile_sku_invalid")
        rows.append({"site_key":key,"regular_request_enabled":key in regular,
            "pilot_request_enabled":key in pilots,"profile_present":policy is not None,
            "used_receipts":sum(x["n"] for x in jobs if x["status"]=="USED"),
            "ready_receipts":sum(x["n"] for x in jobs if x["status"]=="READY"),
            "configured_offers":len(static),"configured_offers_without_job":len(static-occupied),
            "dynamic_discovery_configured":bool(policy and (policy.get("model_profiles") or policy.get("structured_template") or policy.get("manufacturer_template"))),
            "daily_cap":policy["max_drafts_per_day"] if policy else None,
            "window_status":draft_window_status(state=state,route=route,profile=policy,now_epoch=now_epoch) if policy else "NO_PROFILE",
            "new_offer_verified":False,"cadence_homologated":False})
    return {"reports":rows,"sites_checked":len(rows),"used_receipts":sum(x["used_receipts"] for x in rows),
        "regular_requests":sum(x["regular_request_enabled"] for x in rows),
        "cms_writes":0,"d1_writes":0,"publication_calls":0,"automatic_live_authorized":False}

def main():
    query=CloudflareD1HTTPRunner.from_environment(allow_mutations=False)
    profiles=json.loads(VERIFIER_PROFILES.read_text(encoding="utf-8"))
    result=report(query=query,routes=sites(),profiles=profiles,
        regular={x["site_key"] for x in load_requests()},
        pilots={x["site_key"] for x in load_requests(pilot=True)},now_epoch=int(time.time()))
    print("V31_C183_CADENCE="+json.dumps(result,sort_keys=True))
if __name__=="__main__":
    main()
