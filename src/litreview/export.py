"""Export results to Excel, CSV, or JSON."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import List

from litreview.models import Paper

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


def export_json(papers: List[Paper], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump([p.to_dict() for p in papers], f, indent=2, ensure_ascii=False)
    return path


def export_csv(papers: List[Paper], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sorted_papers = sorted(papers, key=lambda x: x.citations, reverse=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=sorted_papers[0].to_dict().keys())
        w.writeheader()
        for p in sorted_papers:
            w.writerow(p.to_dict())
    return path


def export_excel(papers: List[Paper], path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not HAS_OPENPYXL:
        return export_csv(papers, path.with_suffix(".csv"))

    wb = openpyxl.Workbook()
    hf = Font(name="Arial", bold=True, color="FFFFFF", size=11)
    hfl = PatternFill(start_color="1B4F72", end_color="1B4F72", fill_type="solid")
    af = PatternFill(start_color="EBF5FB", end_color="EBF5FB", fill_type="solid")
    df = Font(name="Arial", size=10)
    lf = Font(name="Arial", size=10, color="2471A3", underline="single")
    wa = Alignment(wrap_text=True, vertical="top")
    bd = Border(
        left=Side("thin", "CCCCCC"),
        right=Side("thin", "CCCCCC"),
        top=Side("thin", "CCCCCC"),
        bottom=Side("thin", "CCCCCC"),
    )

    ws = wb.active
    ws.title = "All Papers"
    cols = [
        "#",
        "Title",
        "Authors",
        "Year",
        "Venue",
        "Citations",
        "Category",
        "Source(s)",
        "DOI",
        "URL",
        "Abstract",
    ]
    widths = [5, 55, 25, 7, 25, 10, 22, 25, 30, 45, 60]
    for i, (c, w) in enumerate(zip(cols, widths), 1):
        cl = ws.cell(row=1, column=i, value=c)
        cl.font, cl.fill, cl.alignment, cl.border = hf, hfl, wa, bd
        ws.column_dimensions[get_column_letter(i)].width = w

    sorted_papers = sorted(papers, key=lambda x: x.citations, reverse=True)
    for idx, p in enumerate(sorted_papers):
        r = idx + 2
        vals = [
            idx + 1,
            p.title,
            p.authors,
            p.year,
            p.venue,
            p.citations,
            p.category,
            p.source,
            p.doi,
            p.url,
            p.abstract,
        ]
        for j, v in enumerate(vals):
            cl = ws.cell(row=r, column=j + 1, value=v)
            cl.font, cl.alignment, cl.border = df, wa, bd
            if idx % 2 == 0:
                cl.fill = af
        uc = ws.cell(row=r, column=10)
        if uc.value and str(uc.value).startswith("http"):
            uc.hyperlink = str(uc.value)
            uc.font = lf

    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(papers) + 1}"
    ws.freeze_panes = "A2"

    for sheet_name, group_key in [("By Source", "source"), ("By Category", "category")]:
        ws2 = wb.create_sheet(sheet_name)
        for i, (h, w) in enumerate(zip(["Name", "Count", "Avg Citations"], [30, 12, 15]), 1):
            cl = ws2.cell(row=1, column=i, value=h)
            cl.font, cl.fill, cl.border = hf, hfl, bd
            ws2.column_dimensions[get_column_letter(i)].width = w
        groups: dict = {}
        for p in papers:
            val = getattr(p, group_key)
            keys = [s.strip() for s in val.split(",")] if group_key == "source" else [val]
            for k in keys:
                groups.setdefault(k, []).append(p)
        for i, (k, ps) in enumerate(sorted(groups.items(), key=lambda x: -len(x[1]))):
            r = i + 2
            avg = sum(p.citations for p in ps) / len(ps) if ps else 0
            ws2.cell(row=r, column=1, value=k).font = df
            ws2.cell(row=r, column=2, value=len(ps)).font = df
            ws2.cell(row=r, column=3, value=round(avg, 1)).font = df

    wb.save(path)
    return path
