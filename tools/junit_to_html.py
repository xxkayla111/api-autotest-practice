import sys, xml.etree.ElementTree as ET
from datetime import datetime

xml_path, out_path = sys.argv[1], sys.argv[2]
root = ET.parse(xml_path).getroot()

cases = []
for tc in root.iter("testcase"):
    status = "PASS"
    detail = ""
    for tag in ("failure", "error"):
        child = tc.find(tag)
        if child is not None:
            status = "FAIL"
            detail = (child.get("message") or "").strip().replace("\n", " ")[:200]
            break
    if tc.find("skipped") is not None:
        status = "SKIP"
    name = (tc.get("classname") or "").replace(".", " / ") + " :: " + (tc.get("name") or "")
    cases.append((status, name, float(tc.get("time") or 0), detail))

passed = sum(1 for c in cases if c[0] == "PASS")
failed = sum(1 for c in cases if c[0] == "FAIL")
skipped = sum(1 for c in cases if c[0] == "SKIP")
total_time = sum(c[2] for c in cases)

rows = []
for status, name, dur, detail in cases:
    color = {"PASS": "#1a7f37", "FAIL": "#cf222e", "SKIP": "#9a6700"}[status]
    bg = {"PASS": "#ffffff", "FAIL": "#fff5f5", "SKIP": "#fffbea"}[status]
    rows.append(
        f'<tr style="background:{bg}">'
        f'<td style="color:{color};font-weight:600">{status}</td>'
        f"<td>{name}</td>"
        f'<td style="text-align:right">{dur:.3f}s</td>'
        f"<td style=\"color:#cf222e;font-size:12px\">{detail}</td></tr>"
    )

html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>接口自动化测试结果</title>
<style>
 body{{font-family:-apple-system,"Segoe UI","Microsoft YaHei",sans-serif;margin:24px;color:#1f2328}}
 h1{{font-size:20px;margin-bottom:4px}}
 .meta{{color:#656d76;font-size:13px;margin-bottom:16px}}
 .cards{{display:flex;gap:12px;margin-bottom:18px}}
 .card{{border:1px solid #d0d7de;border-radius:8px;padding:10px 18px;min-width:110px}}
 .card b{{display:block;font-size:22px;margin-top:2px}}
 table{{border-collapse:collapse;width:100%;font-size:13px}}
 th,td{{border:1px solid #d0d7de;padding:6px 8px;text-align:left}}
 th{{background:#f6f8fa}}
</style></head><body>
<h1>接口自动化测试结果</h1>
<div class="meta">生成时间 {datetime.now():%Y-%m-%d %H:%M:%S}　|　被测：http://120.26.105.183/api　|　项目：pytest + requests</div>
<div class="cards">
 <div class="card">用例总数<b>{len(cases)}</b></div>
 <div class="card" style="color:#1a7f37">通过<b>{passed}</b></div>
 <div class="card" style="color:#cf222e">失败<b>{failed}</b></div>
 <div class="card" style="color:#9a6700">跳过<b>{skipped}</b></div>
 <div class="card">总耗时<b>{total_time:.2f}s</b></div>
</div>
<table><thead><tr><th style="width:70px">结果</th><th>用例</th><th style="width:80px">耗时</th><th style="width:220px">失败信息</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody></table>
</body></html>"""

with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
print(f"生成 {out_path}，共 {len(cases)} 条（通过 {passed} / 失败 {failed}）")