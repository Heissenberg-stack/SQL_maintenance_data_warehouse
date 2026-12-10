import json, os, re, uuid, shutil, sys
OUT = sys.argv[1]; SERVER = sys.argv[2]; THEME = sys.argv[3]
NAME = "Maintenance Dashboard"
shutil.rmtree(OUT, ignore_errors=True)
SM = f"{OUT}/{NAME}.SemanticModel"; RP = f"{OUT}/{NAME}.Report"
def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\r\n").write(text)
def wj(path, obj): w(path, json.dumps(obj, indent=2))
S = "https://developer.microsoft.com/json-schemas/fabric/"

# ---------------- project files ----------------
wj(f"{OUT}/{NAME}.pbip", {"$schema": S+"pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
    "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
w(f"{OUT}/.gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
wj(f"{SM}/definition.pbism", {"$schema": S+"item/semanticModel/definitionProperties/1.0.0/schema.json", "version": "4.2", "settings": {}})
wj(f"{RP}/definition.pbir", {"$schema": S+"item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
    "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})

# ---------------- semantic model (TMDL) ----------------
D = f"{SM}/definition"
w(f"{D}/database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
w(f"{D}/expressions.tmdl",
  f'expression SqlServer = "{SERVER}" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n\tlineageTag: {uuid.uuid4()}\n\n'
  f'expression SqlDatabase = "MaintenanceDW" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n\tlineageTag: {uuid.uuid4()}\n')

T = {  # table: (view, [(col, type, hidden, extra)])
 "Tickets": ("vw_fact_ticket", [
   ("ticket_number","string",False,None),("created_date_key","int64",True,None),("completed_date_key","int64",True,None),
   ("status_date_key","int64",True,None),("resolved_date_key","int64",True,None),
   ("created_datetime","dateTime",False,None),("completed_datetime","dateTime",False,None),
   ("priority_key","int64",True,None),("status_key","int64",True,None),("contractor_key","int64",True,None),
   ("supervisor_key","int64",True,None),("location_key","int64",True,None),("category_key","int64",True,None),
   ("channel_key","int64",True,None),("technician_key","int64",True,None),
   ("resolution_hours","double",False,None),("is_resolution_outlier","boolean",True,None),
   ("sms_rating","string",False,None),("sms_rating_score","int64",False,None),
   ("calls_last_90_days","int64",False,None),("calls_last_1_year","int64",False,None),
   ("status_group","string",False,None),("sla_target_hours","double",True,None),
   ("is_open","boolean",True,None),("is_completed","boolean",True,None),("is_time_valid","boolean",True,None),
   ("sla_met","int64",True,None),("is_open_overdue","boolean",True,None),("open_age_days","double",False,None)]),
 "Date": ("vw_date", [("date_key","int64",True,None),("date","dateTime",False,"key"),("year","int64",False,None),
   ("quarter","int64",True,None),("quarter_name","string",False,None),("month","int64",True,None),
   ("month_name","string",False,"sort:month"),("month_short","string",False,"sort:month"),("year_month","string",False,None),
   ("month_start","dateTime",False,None),("day","int64",False,None),("day_of_week","int64",True,None),
   ("day_name","string",False,"sort:day_of_week"),("is_weekend","boolean",False,None),("half_month","int64",False,None)]),
 "Priority": ("vw_priority", [("priority_key","int64",True,None),("priority_code","string",False,"sort:sort_order"),
   ("priority_name","string",False,"sort:sort_order"),("sla_target_hours","double",False,None),("sort_order","int64",True,None)]),
 "Status": ("vw_status", [("status_key","int64",True,None),("status_name","string",False,"sort:sort_order"),
   ("status_group","string",False,"sort:status_group_sort"),("status_group_sort","int64",True,None),("sort_order","int64",True,None)]),
 "Contractor": ("vw_contractor", [("contractor_key","int64",True,None),("contractor_bp","string",False,None),("contractor_name","string",False,None)]),
 "Supervisor": ("vw_supervisor", [("supervisor_key","int64",True,None),("supervisor_bp","string",False,None),("supervisor_name","string",False,None)]),
 "Location": ("vw_location", [("location_key","int64",True,None),("functional_location","string",False,None),("region","string",False,None),
   ("portfolio","string",False,None),("asset_type","string",False,None),("building","string",False,None),("floor","string",False,None),("unit","string",False,None)]),
 "Category": ("vw_category", [("category_key","int64",True,None),("category_1","string",False,None),("category_2","string",False,None),
   ("category_3","string",False,None),("category_4","string",False,None)]),
 "Channel": ("vw_channel", [("channel_key","int64",True,None),("source_id","string",False,None),("app_name","string",False,None)]),
 "Technician": ("vw_technician", [("technician_key","int64",True,None),("technician_name","string",False,None)]),
}
def q(n): return f"'{n}'" if re.search(r"[^A-Za-z0-9_]", n) else n

M = []  # (name, folder, format, dax)
def m(name, folder, fmt, dax): M.append((name, folder, fmt, dax.strip()))
P="0.0%"; N="#,0"; H="#,0.0"
m("Tickets Created","1 Volume",N,"COUNTROWS ( Tickets )")
m("Tickets Resolved","1 Volume",N,"CALCULATE ( COUNTROWS ( Tickets ), USERELATIONSHIP ( Tickets[resolved_date_key], 'Date'[date_key] ), NOT ISBLANK ( Tickets[resolved_date_key] ) )")
m("Tickets Completed","1 Volume",N,"CALCULATE ( [Tickets Resolved], Tickets[status_group] = \"Completed\" )")
m("Tickets Not Executed","1 Volume",N,"CALCULATE ( [Tickets Resolved], Tickets[status_group] = \"Not executed\" )")
m("Net Backlog Change","1 Volume",N,"[Tickets Created] - [Tickets Resolved]")
m("Tickets Created PM","1 Volume",N,"CALCULATE ( [Tickets Created], DATEADD ( 'Date'[date], -1, MONTH ) )")
m("Tickets Created MoM %","1 Volume",P,"DIVIDE ( [Tickets Created] - [Tickets Created PM], [Tickets Created PM] )")
m("Tickets Created PY","1 Volume",N,"CALCULATE ( [Tickets Created], SAMEPERIODLASTYEAR ( 'Date'[date] ) )")
m("Tickets Created YoY %","1 Volume",P,"DIVIDE ( [Tickets Created] - [Tickets Created PY], [Tickets Created PY] )")
m("Open Tickets Now","2 Backlog",N,"CALCULATE ( COUNTROWS ( Tickets ), Tickets[is_open] = TRUE (), REMOVEFILTERS ( 'Date' ) )")
m("Open Overdue Now","2 Backlog",N,"CALCULATE ( COUNTROWS ( Tickets ), Tickets[is_open_overdue] = TRUE (), REMOVEFILTERS ( 'Date' ) )")
m("Open Overdue %","2 Backlog",P,"DIVIDE ( [Open Overdue Now], [Open Tickets Now] )")
m("Avg Open Age (days)","2 Backlog",H,"CALCULATE ( AVERAGE ( Tickets[open_age_days] ), REMOVEFILTERS ( 'Date' ) )")
m("Backlog at Period End","2 Backlog",N,"""
VAR EndKey = MAX ( 'Date'[date_key] )
RETURN
    CALCULATE (
        COUNTROWS ( Tickets ),
        REMOVEFILTERS ( 'Date' ),
        FILTER (
            ALL ( Tickets[created_date_key], Tickets[resolved_date_key] ),
            Tickets[created_date_key] <= EndKey
                && ( ISBLANK ( Tickets[resolved_date_key] ) || Tickets[resolved_date_key] > EndKey )
        )
    )""")
m("Completion Rate %","2 Backlog",P,"DIVIDE ( CALCULATE ( COUNTROWS ( Tickets ), Tickets[status_group] = \"Completed\" ), [Tickets Created] )")
m("Not Executed Rate %","2 Backlog",P,"DIVIDE ( CALCULATE ( COUNTROWS ( Tickets ), Tickets[status_group] = \"Not executed\" ), [Tickets Created] )")
m("Avg Resolution Hours","3 Resolution time",H,"CALCULATE ( AVERAGE ( Tickets[resolution_hours] ), Tickets[is_time_valid] = TRUE () )")
m("Median Resolution Hours","3 Resolution time",H,"CALCULATE ( MEDIAN ( Tickets[resolution_hours] ), Tickets[is_time_valid] = TRUE () )")
m("P90 Resolution Hours","3 Resolution time",H,"CALCULATE ( PERCENTILE.INC ( Tickets[resolution_hours], 0.9 ), Tickets[is_time_valid] = TRUE () )")
m("Avg Resolution Days","3 Resolution time",H,"DIVIDE ( [Avg Resolution Hours], 24 )")
m("SLA Judged Tickets","4 SLA",N,"CALCULATE ( COUNTROWS ( Tickets ), NOT ISBLANK ( Tickets[sla_met] ) )")
m("SLA Met Tickets","4 SLA",N,"CALCULATE ( COUNTROWS ( Tickets ), Tickets[sla_met] = 1 )")
m("SLA Breached Tickets","4 SLA",N,"CALCULATE ( COUNTROWS ( Tickets ), Tickets[sla_met] = 0 )")
m("SLA Compliance %","4 SLA",P,"DIVIDE ( [SLA Met Tickets], [SLA Judged Tickets] )")
m("SLA Target %","4 SLA",P,"0.9")
m("SLA Gap to Target","4 SLA",P,"[SLA Compliance %] - [SLA Target %]")
m("Rated Tickets","5 Feedback",N,"CALCULATE ( COUNTROWS ( Tickets ), NOT ISBLANK ( Tickets[sms_rating_score] ) )")
m("Rating Response %","5 Feedback",P,"DIVIDE ( [Rated Tickets], CALCULATE ( COUNTROWS ( Tickets ), Tickets[status_group] = \"Completed\" ) )")
m("Avg SMS Rating","5 Feedback","0.00","AVERAGE ( Tickets[sms_rating_score] )")
m("CSAT %","5 Feedback",P,"DIVIDE ( CALCULATE ( COUNTROWS ( Tickets ), Tickets[sms_rating_score] >= 3 ), [Rated Tickets] )")
m("Repeat Call Tickets","5 Feedback",N,"CALCULATE ( COUNTROWS ( Tickets ), Tickets[calls_last_90_days] >= 3 )")
m("Repeat Call %","5 Feedback",P,"DIVIDE ( [Repeat Call Tickets], [Tickets Created] )")
m("Contractor Share %","6 Ranking",P,"DIVIDE ( [Tickets Created], CALCULATE ( [Tickets Created], ALLSELECTED ( Contractor ) ) )")
m("Tickets per Unit","6 Ranking","#,0.00","DIVIDE ( [Tickets Created], DISTINCTCOUNT ( Tickets[location_key] ) )")
m("Data Through","7 Labels",None,"\"Data through \" & FORMAT ( CALCULATE ( MAX ( Tickets[created_datetime] ), REMOVEFILTERS () ), \"d mmm yyyy\" )")

def table_tmdl(tname, view, cols):
    out = [f"table {q(tname)}", f"\tlineageTag: {uuid.uuid4()}"]
    if tname == "Date": out.insert(1, "\tdataCategory: Time")
    out.append("")
    if tname == "Tickets":
        for name, folder, fmt, dax in M:
            if "\n" in dax:
                body = "\n".join("\t\t\t" + l if l.strip() else "" for l in dax.split("\n"))
                out.append(f"\tmeasure {q(name)} = ```\n{body}\n\t\t\t```")
            else:
                out.append(f"\tmeasure {q(name)} = {dax}")
            if fmt: out.append(f"\t\tformatString: {fmt}")
            out.append(f"\t\tdisplayFolder: {folder}")
            out.append(f"\t\tlineageTag: {uuid.uuid4()}")
            out.append("")
    for c, typ, hidden, extra in cols:
        out.append(f"\tcolumn {q(c)}")
        out.append(f"\t\tdataType: {typ}")
        if typ == "dateTime": out.append("\t\tformatString: " + ("yyyy-mm-dd" if tname=="Date" else "yyyy-mm-dd hh:nn"))
        if typ == "int64" and not c.endswith("_key"): out.append("\t\tformatString: 0")
        if hidden: out.append("\t\tisHidden")
        if extra == "key": out.append("\t\tisKey")
        if extra and extra.startswith("sort:"): out.append(f"\t\tsortByColumn: {extra[5:]}")
        out.append(f"\t\tlineageTag: {uuid.uuid4()}")
        out.append("\t\tsummarizeBy: none")
        out.append(f"\t\tsourceColumn: {c}")
        out.append("")
    if tname == "Date":
        src = ("\t\t\t\tlet\n\t\t\t\t    Source = Sql.Database(SqlServer, SqlDatabase),\n"
               "\t\t\t\t    Data = Source{[Schema=\"pbi\", Item=\"vw_date\"]}[Data],\n"
               "\t\t\t\t    Fact = Source{[Schema=\"pbi\", Item=\"vw_fact_ticket\"]}[Data],\n"
               "\t\t\t\t    MinKey = List.Min(Fact[created_date_key]),\n"
               "\t\t\t\t    MaxKey = List.Max(Fact[created_date_key]),\n"
               "\t\t\t\t    FirstDay = #date(Number.IntegerDivide(MinKey, 10000), Number.Mod(Number.IntegerDivide(MinKey, 100), 100), 1),\n"
               "\t\t\t\t    LastDay = Date.EndOfMonth(#date(Number.IntegerDivide(MaxKey, 10000), Number.Mod(Number.IntegerDivide(MaxKey, 100), 100), 1)),\n"
               "\t\t\t\t    Kept = Table.SelectRows(Data, each Date.From([date]) >= FirstDay and Date.From([date]) <= LastDay)\n"
               "\t\t\t\tin\n\t\t\t\t    Kept")
        out += [f"\tpartition {q(tname)} = m", "\t\tmode: import", "\t\tsource =", src, ""]
        return "\n".join(out)
    src = ("\t\t\t\tlet\n\t\t\t\t    Source = Sql.Database(SqlServer, SqlDatabase),\n"
           f"\t\t\t\t    Data = Source{{[Schema=\"pbi\", Item=\"{view}\"]}}[Data]\n\t\t\t\tin\n\t\t\t\t    Data")
    out += [f"\tpartition {q(tname)} = m", "\t\tmode: import", "\t\tsource =", src, ""]
    return "\n".join(out)
for tname, (view, cols) in T.items():
    w(f"{D}/tables/{tname}.tmdl", table_tmdl(tname, view, cols))

rels = [("created_date_key","Date","date_key",True),("resolved_date_key","Date","date_key",False),
        ("priority_key","Priority","priority_key",True),("status_key","Status","status_key",True),
        ("contractor_key","Contractor","contractor_key",True),("supervisor_key","Supervisor","supervisor_key",True),
        ("location_key","Location","location_key",True),("category_key","Category","category_key",True),
        ("channel_key","Channel","channel_key",True),("technician_key","Technician","technician_key",True)]
R=[]
for fc, dt, dc, active in rels:
    R.append(f"relationship {uuid.uuid4()}")
    if not active: R.append("\tisActive: false")
    R.append(f"\tfromColumn: Tickets.{fc}\n\ttoColumn: {q(dt)}.{dc}\n")
w(f"{D}/relationships.tmdl", "\n".join(R))
w(f"{D}/model.tmdl", "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tdiscourageImplicitMeasures\n\tsourceQueryCulture: en-US\n\n"
  + "".join(f"ref table {q(t)}\n" for t in T))

# ---------------- report (PBIR) ----------------
RD = f"{RP}/definition"
wj(f"{RD}/version.json", {"$schema": S+"item/report/definition/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
wj(f"{RD}/report.json", {"$schema": S+"item/report/definition/report/1.0.0/schema.json",
    "themeCollection": {"baseTheme": {"name": "CY19SU06", "reportVersionAtImport": "5.55", "type": "SharedResources"},
                        "customTheme": {"name": "MaintenanceNavy.json", "reportVersionAtImport": "5.55", "type": "RegisteredResources"}},
    "layoutOptimization": "None",
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources",
        "items": [{"name": "CY19SU06", "path": "BaseThemes/CY19SU06.json", "type": "BaseTheme"}]},
        {"name": "RegisteredResources", "type": "RegisteredResources",
        "items": [{"name": "MaintenanceNavy.json", "path": "MaintenanceNavy.json", "type": "CustomTheme"}]}]})
os.makedirs(f"{RP}/StaticResources/RegisteredResources", exist_ok=True)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "theme_navy.json"), f"{RP}/StaticResources/RegisteredResources/MaintenanceNavy.json")
os.makedirs(f"{RP}/StaticResources/SharedResources/BaseThemes", exist_ok=True)
shutil.copy(THEME, f"{RP}/StaticResources/SharedResources/BaseThemes/CY19SU06.json")
def lit(v): return {"expr": {"Literal": {"Value": v}}}
def fld(ref):
    t, c = ref.split(".", 1)
    if c.startswith("[") :
        c = c[1:-1]; return {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, f"{t}.{c}", c
    return {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, f"{t}.{c}", c
def visual(vtype, x, y, wd, ht, roles, title=None, sort=None):
    qs = {}
    for role, refs in roles.items():
        projs = []
        for r in refs:
            f, qr, nq = fld(r)
            p = {"field": f, "queryRef": qr, "nativeQueryRef": nq}
            if role in ("Category", "Rows") and vtype != "tableEx": p["active"] = True
            projs.append(p)
        qs[role] = {"projections": projs}
    v = {"visualType": vtype, "query": {"queryState": qs}, "drillFilterOtherVisuals": True}
    if sort:
        f, _, _ = fld(sort[0]); v["query"]["sortDefinition"] = {"sort": [{"field": f, "direction": sort[1]}], "isDefaultSort": True}
    if title:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": lit("true"), "text": lit("'" + title.replace("'", "''") + "'")}}]}
    return {"x": x, "y": y, "wd": wd, "ht": ht, "v": v}

F="Tickets"
def cards(names, y=74):
    out=[]; n=len(names); W=(1240-(n-1)*10)/n
    for i, nm in enumerate(names):
        out.append(visual("card", 20+i*(W+10), y, W, 96, {"Values": [f"{F}.[{nm}]"]}))
    return out
SUB = {"Overview": "Ticket volume, backlog, SLA and satisfaction at a glance",
       "SLA": "Completion within target: E 4h, P1 24h, P2 72h, P3 7 days, FR 14 days",
       "Contractors": "Service provider scorecard",
       "Locations": "Where the work comes from: portfolio, asset type, region, building",
       "Backlog": "Open tickets right now and how the backlog moves month to month"}
def header(page):
    paras = [{"textRuns": [{"value": page, "textStyle": {"fontFamily": "Segoe UI Semibold", "fontSize": "20pt", "color": "#0B3C5D"}}]},
             {"textRuns": [{"value": SUB[page], "textStyle": {"fontFamily": "Segoe UI", "fontSize": "10pt", "color": "#6B7280"}}]}]
    v = {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paras}}]}, "drillFilterOtherVisuals": True}
    return {"x": 20, "y": 6, "wd": 560, "ht": 58, "v": v}
def slicers(page):
    return [header(page)] + [visual("slicer", 590+i*170, 10, 160, 54, {"Values": [r]}, t) for i,(r,t) in enumerate(
        [("Date.year_month","Month"),("Priority.priority_code","Priority"),("Contractor.contractor_name","Contractor"),("Location.portfolio","Portfolio")])]
pages = {
 "Overview": slicers("Overview") + cards(["Tickets Created","Tickets Resolved","Open Tickets Now","SLA Compliance %","Median Resolution Hours","CSAT %"], 74) + [
   visual("lineChart",20,185,615,250,{"Category":["Date.month_start"],"Y":[f"{F}.[Tickets Created]",f"{F}.[Tickets Resolved]"]},"Tickets created vs resolved by month"),
   visual("clusteredColumnChart",645,185,615,250,{"Category":["Date.month_start"],"Y":[f"{F}.[Backlog at Period End]"]},"Backlog at month end"),
   visual("clusteredBarChart",20,445,405,260,{"Category":["Category.category_3"],"Y":[f"{F}.[Tickets Created]"]},"Tickets by trade",(f"{F}.[Tickets Created]","Descending")),
   visual("donutChart",435,445,405,260,{"Category":["Priority.priority_code"],"Y":[f"{F}.[Tickets Created]"]},"Tickets by priority"),
   visual("clusteredBarChart",850,445,410,260,{"Category":["Channel.app_name"],"Y":[f"{F}.[Tickets Created]"]},"Tickets by channel",(f"{F}.[Tickets Created]","Descending"))],
 "SLA": slicers("SLA") + cards(["SLA Compliance %","SLA Judged Tickets","SLA Met Tickets","SLA Breached Tickets","Median Resolution Hours","P90 Resolution Hours"]) + [
   visual("clusteredColumnChart",20,185,615,250,{"Category":["Priority.priority_code"],"Y":[f"{F}.[SLA Compliance %]"]},"SLA compliance by priority"),
   visual("lineChart",645,185,615,250,{"Category":["Date.month_start"],"Y":[f"{F}.[SLA Compliance %]",f"{F}.[SLA Target %]"]},"SLA compliance trend vs 90% goal"),
   visual("tableEx",20,445,1240,260,{"Values":["Priority.priority_code","Priority.priority_name","Priority.sla_target_hours",f"{F}.[Tickets Created]",f"{F}.[SLA Judged Tickets]",f"{F}.[SLA Met Tickets]",f"{F}.[SLA Breached Tickets]",f"{F}.[SLA Compliance %]",f"{F}.[Median Resolution Hours]",f"{F}.[P90 Resolution Hours]"]},"SLA by priority (targets: E 4h, P1 24h, P2 72h, P3 7d, FR 14d)")],
 "Contractors": slicers("Contractors") + [
   visual("clusteredBarChart",20,70,615,635,{"Category":["Contractor.contractor_name"],"Y":[f"{F}.[SLA Compliance %]"]},"SLA compliance by contractor",(f"{F}.[SLA Compliance %]","Descending")),
   visual("tableEx",645,70,615,635,{"Values":["Contractor.contractor_name",f"{F}.[Tickets Created]",f"{F}.[Contractor Share %]",f"{F}.[Completion Rate %]",f"{F}.[Not Executed Rate %]",f"{F}.[SLA Compliance %]",f"{F}.[Median Resolution Hours]",f"{F}.[Open Tickets Now]",f"{F}.[Open Overdue Now]",f"{F}.[CSAT %]"]},"Contractor scorecard",(f"{F}.[Tickets Created]","Descending"))],
 "Locations": slicers("Locations") + [
   visual("clusteredBarChart",20,70,405,300,{"Category":["Location.portfolio"],"Y":[f"{F}.[Tickets Created]"]},"Tickets by portfolio",(f"{F}.[Tickets Created]","Descending")),
   visual("clusteredColumnChart",435,70,405,300,{"Category":["Location.asset_type"],"Y":[f"{F}.[Tickets per Unit]"]},"Tickets per unit by asset type"),
   visual("clusteredBarChart",850,70,410,300,{"Category":["Location.region"],"Y":[f"{F}.[SLA Compliance %]"]},"SLA compliance by region"),
   visual("tableEx",20,380,1240,325,{"Values":["Location.portfolio","Location.building",f"{F}.[Tickets Created]",f"{F}.[Tickets per Unit]",f"{F}.[Open Tickets Now]",f"{F}.[SLA Compliance %]",f"{F}.[Median Resolution Hours]",f"{F}.[Repeat Call %]"]},"Buildings",(f"{F}.[Tickets Created]","Descending"))],
 "Backlog": slicers("Backlog") + cards(["Open Tickets Now","Open Overdue Now","Open Overdue %","Avg Open Age (days)","Completion Rate %","Not Executed Rate %"]) + [
   visual("clusteredBarChart",20,185,405,260,{"Category":["Status.status_name"],"Y":[f"{F}.[Open Tickets Now]"]},"Open tickets by status",(f"{F}.[Open Tickets Now]","Descending")),
   visual("clusteredColumnChart",435,185,405,260,{"Category":["Priority.priority_code"],"Y":[f"{F}.[Open Tickets Now]",f"{F}.[Open Overdue Now]"]},"Open and overdue by priority"),
   visual("clusteredBarChart",850,185,410,260,{"Category":["Contractor.contractor_name"],"Y":[f"{F}.[Open Overdue Now]"]},"Overdue open tickets by contractor",(f"{F}.[Open Overdue Now]","Descending")),
   visual("lineChart",20,455,1240,250,{"Category":["Date.month_start"],"Y":[f"{F}.[Backlog at Period End]",f"{F}.[Net Backlog Change]"]},"Backlog trend and monthly net change")],
}
order=[]
for i,(pname, vis) in enumerate(pages.items()):
    pid = f"page{i+1:02d}"; order.append(pid)
    wj(f"{RD}/pages/{pid}/page.json", {"$schema": S+"item/report/definition/page/1.0.0/schema.json",
        "name": pid, "displayName": pname, "displayOption": "FitToPage", "height": 720, "width": 1280})
    for j, vv in enumerate(vis):
        vid = f"{pid}v{j+1:02d}"
        pos = {"x": round(vv["x"],1), "y": vv["y"], "z": j*1000, "width": round(vv["wd"],1), "height": vv["ht"], "tabOrder": j*1000}
        wj(f"{RD}/pages/{pid}/visuals/{vid}/visual.json", {"$schema": S+"item/report/definition/visualContainer/1.0.0/schema.json",
            "name": vid, "position": pos, "visual": vv["v"]})
wj(f"{RD}/pages/pages.json", {"$schema": S+"item/report/definition/pagesMetadata/1.0.0/schema.json", "pageOrder": order, "activePageName": order[0]})
print("ok")
