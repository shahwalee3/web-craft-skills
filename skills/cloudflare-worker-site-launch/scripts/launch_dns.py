"""Launch step for example.com (run once, 11 December 2026).

1. Removes the old root A record that pointed at a registrar parking page (203.0.113.10), so the
   Worker's custom domain can take the root. Mail records are not touched.
2. Adds one zone redirect rule: www.example.com/* -> https://example.com/* (301).

Reads the Cloudflare token from the private env file given as the first argument. Prints no secret.
"""
import json
import sys
import urllib.error
import urllib.request

ZONE_NAME = "example.com"
OLD_A = "203.0.113.10"


def env(path):
    d = {}
    for line in open(path, encoding="utf-8"):
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.strip().split("=", 1)
            d[k.replace("export ", "").strip()] = v.strip().strip('"').strip("'")
    return d


def main():
    tok = env(sys.argv[1])["CLOUDFLARE_API_TOKEN"]

    def api(method, path, body=None):
        req = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        try:
            return json.load(urllib.request.urlopen(req))
        except urllib.error.HTTPError as e:
            return {"success": False, "status": e.code, "body": e.read()[:300].decode("utf-8", "ignore")}

    zid = api("GET", "/zones?name=" + ZONE_NAME)["result"][0]["id"]
    recs = api("GET", "/zones/%s/dns_records?type=A&name=%s" % (zid, ZONE_NAME))["result"]
    for r in recs:
        if r["content"] == OLD_A:
            out = api("DELETE", "/zones/%s/dns_records/%s" % (zid, r["id"]))
            print("root A record", OLD_A, "removed:", out.get("success"), out.get("status", ""), out.get("body", ""))
        else:
            print("root A record with another value left alone:", r["content"])
    if not recs:
        print("no root A record present")

    rule = {"description": "www to root", "expression": '(http.host eq "www.%s")' % ZONE_NAME, "action": "redirect",
            "action_parameters": {"from_value": {"status_code": 301, "preserve_query_string": True,
                                                 "target_url": {"expression": 'concat("https://%s", http.request.uri.path)' % ZONE_NAME}}}}
    cur = api("GET", "/zones/%s/rulesets/phases/http_request_dynamic_redirect/entrypoint" % zid)
    rules = [r for r in (cur.get("result") or {}).get("rules", []) if r.get("description") != "www to root"]
    for r in rules:   # keep any existing rule exactly as it is
        for k in ("id", "version", "last_updated", "ref"):
            r.pop(k, None)
    out = api("PUT", "/zones/%s/rulesets/phases/http_request_dynamic_redirect/entrypoint" % zid, {"rules": rules + [rule]})
    print("www redirect rule set:", out.get("success"), out.get("status", ""), out.get("body", ""))


if __name__ == "__main__":
    main()
