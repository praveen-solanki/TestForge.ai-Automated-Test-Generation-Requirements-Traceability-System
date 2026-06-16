import os
import datetime
from neo4j_driver import driver
import config

def generate_svg(percentage, color):
    # standard shields.io flat badge template
    # req coverage | percentage%
    # width around 110, split 85 / 45
    text_left = "req coverage"
    text_right = f"{percentage:.1f}%"
    
    w_left = 85
    w_right = 45
    w_total = w_left + w_right
    
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w_total}" height="20" role="img" aria-label="{text_left}: {text_right}">
  <title>{text_left}: {text_right}</title>
  <linearGradient id="s" x2="0" y2="100%">
    <stop offset="0" stop-color="#bbb" stop-opacity=".1"/>
    <stop offset="1" stop-opacity=".1"/>
  </linearGradient>
  <clipPath id="r">
    <rect width="{w_total}" height="20" rx="3" fill="#fff"/>
  </clipPath>
  <g clip-path="url(#r)">
    <rect width="{w_left}" height="20" fill="#555"/>
    <rect x="{w_left}" width="{w_right}" height="20" fill="{color}"/>
    <rect width="{w_total}" height="20" fill="url(#s)"/>
  </g>
  <g fill="#fff" text-anchor="middle" font-family="Verdana,Geneva,DejaVu Sans,sans-serif" text-rendering="geometricPrecision" font-size="110">
    <text aria-hidden="true" x="{w_left * 10 / 2}" y="150" fill="#010101" fill-opacity=".3" transform="scale(.1)" textLength="{(w_left - 10) * 10}">{text_left}</text>
    <text x="{w_left * 10 / 2}" y="140" transform="scale(.1)" fill="#fff" textLength="{(w_left - 10) * 10}">{text_left}</text>
    <text aria-hidden="true" x="{(w_left + w_right / 2) * 10}" y="150" fill="#010101" fill-opacity=".3" transform="scale(.1)" textLength="{(w_right - 10) * 10}">{text_right}</text>
    <text x="{(w_left + w_right / 2) * 10}" y="140" transform="scale(.1)" fill="#fff" textLength="{(w_right - 10) * 10}">{text_right}</text>
  </g>
</svg>"""
    return svg

def run():
    try:
        total_res = driver.run_query("MATCH (r:Requirement) RETURN count(r) as total")
        covered_res = driver.run_query("MATCH (r:Requirement)<-[:IMPLEMENTS]-(:Function) RETURN count(DISTINCT r) as covered")
        test_res = driver.run_query("MATCH (r:Requirement)-[:VERIFIED_BY]->(:TestCase) RETURN count(DISTINCT r) as test_covered")
        
        total = total_res[0]['total'] if total_res else 0
        covered = covered_res[0]['covered'] if covered_res else 0
        test_covered = test_res[0]['test_covered'] if test_res else 0
        
    except Exception as e:
        print(f"Error querying Neo4j for coverage badge: {e}")
        return False
        
    ghost_count = total - covered
    
    if total > 0:
        coverage_pct = (covered / total) * 100
        test_pct = (test_covered / total) * 100
        ghost_pct = (ghost_count / total) * 100
    else:
        coverage_pct = 0.0
        test_pct = 0.0
        ghost_pct = 0.0
        
    if coverage_pct >= 80:
        color = "#4c1" # green
        color_name = "green"
    elif coverage_pct >= 60:
        color = "#db1" # yellow
        color_name = "yellow"
    else:
        color = "#e05" # red
        color_name = "red"
        
    svg_content = generate_svg(coverage_pct, color)
    
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    svg_path = os.path.join(config.OUTPUT_DIR, "coverage_badge.svg")
    with open(svg_path, "w") as f:
        f.write(svg_content)
        
    summary_path = os.path.join(config.OUTPUT_DIR, "coverage_summary.txt")
    timestamp = datetime.datetime.now().isoformat()
    
    summary_content = f"""  Total Requirements : {total}
  Implemented        : {covered}  ({coverage_pct:.1f}%)
  Ghost Nodes        : {ghost_count}  ({ghost_pct:.1f}%)
  Test Coverage      : {test_covered}  ({test_pct:.1f}%)
  Badge Color        : {color_name}
  Generated At       : {timestamp}
"""
    with open(summary_path, "w") as f:
        f.write(summary_content)
        
    print(f"Badge SVG saved to: unified_kg/outputs/coverage_badge.svg")
    print(f"Add this line to your README.md:\n![Req Coverage](unified_kg/outputs/coverage_badge.svg)")

if __name__ == "__main__":
    run()
