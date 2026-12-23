"""Data analysis agent; model can request only parameterised aggregations."""
import argparse, json, pathlib, pandas as pd
from runtime import Agent

DF = pd.read_csv("sales.csv")
NUMERIC = set(DF.select_dtypes(include="number").columns)
def schema() -> str:
    return ", ".join(f"{c}:{DF[c].dtype}" for c in DF.columns)
def aggregate(group_by: str, column: str, how: str = "sum", top: int = 5) -> str:
    if group_by not in DF.columns or column not in DF.columns: return "unknown column"
    if column not in NUMERIC and how != "count": return "numeric column required"
    if how not in {"sum","mean","count","max"}: return "unsupported aggregation"
    top=max(1,min(int(top),20))
    out=getattr(DF.groupby(group_by)[column],how)().sort_values(ascending=False).head(top)
    return out.to_string()
def write_findings(text: str) -> str:
    pathlib.Path("findings.md").write_text(text, encoding="utf-8")
    return "findings.md written"

def filter_count(column: str, op: str, value: float) -> str:
    if column not in DF.columns or op not in {">","<","=="}: return "invalid filter"
    if column not in NUMERIC: return "numeric column required"
    mask={">":DF[column]>value,"<":DF[column]<value,"==":DF[column]==value}[op]
    return f"{int(mask.sum())} rows match {column} {op} {value}"
TOOLS={
 "schema":{"fn":schema,"args":[],"desc":"Inspect CSV columns and dtypes. Must be called first."},
 "aggregate":{"fn":aggregate,"args":["group_by","column"],"desc":"Parameterized grouped sum/mean/count/max; optional how and top."},
 "filter_count":{"fn":filter_count,"args":["column","op","value"],"desc":"Count rows matching numeric comparison."},
 "write_findings":{"fn":write_findings,"args":["text"],"desc":"Write the three business questions, evidence and answers to findings.md."}
}
def main():
    p=argparse.ArgumentParser(); p.add_argument("--csv",default="sales.csv"); args=p.parse_args()
    global DF
    DF=pd.read_csv(args.csv)
    a=Agent(TOOLS,"You are a business data analyst. First call schema. Then answer exactly three questions using only aggregate and filter_count tools; never execute code. Then call write_findings with args as a JSON object containing exactly the key text, whose value is the complete markdown string. Example: action=write_findings, args={\"text\":\"## Findings\\n...\"}. Never pass the markdown directly as args or use another key. Questions: (1) Which regions have the highest total sales? (2) Which products have the highest average sales? (3) How many orders have sales greater than 20000? Write findings.md with all three questions, evidence and answers.")
    result=a.run("Inspect the schema, answer the three business questions, and write findings.md.")
    pathlib.Path("traces/data_analysis.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="trace"},indent=2))
if __name__=="__main__": main()
