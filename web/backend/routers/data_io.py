import io

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import text

from web.backend.auth import require_admin
from web.backend.database import get_db, engine
from tradingagents.dataflows.db_models import DataCollectionBase

router = APIRouter()

SKIP_TABLES = {"collector_registry", "collection_log", "collector_config", "sqlite_sequence"}


@router.get("/tables")
async def list_tables(current_user=Depends(require_admin), db: Session = Depends(get_db)):
    """List all data tables with row counts."""
    tables = []
    for name in DataCollectionBase.metadata.tables:
        if name in SKIP_TABLES:
            continue
        try:
            count = db.execute(text(f"SELECT COUNT(*) FROM {name}")).scalar()
            tables.append({"name": name, "row_count": count})
        except Exception:
            tables.append({"name": name, "row_count": 0})
    return tables


@router.get("/export/{table}")
async def export_table(
    table: str,
    format: str = "csv",
    limit: int = 100000,
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Export table data as CSV or JSON."""
    if table not in DataCollectionBase.metadata.tables:
        raise HTTPException(404, f"表 {table} 不存在")
    if table in SKIP_TABLES:
        raise HTTPException(400, f"表 {table} 不可导出")

    try:
        df = pd.read_sql(f"SELECT * FROM {table} LIMIT {limit}", engine)
    except Exception as e:
        raise HTTPException(500, f"导出失败: {str(e)}")

    if format == "json":
        content = df.to_json(orient="records", force_ascii=False, indent=2)
        return Response(
            content.encode("utf-8"),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={table}.json"},
        )
    else:  # csv
        content = df.to_csv(index=False)
        return Response(
            content.encode("utf-8-sig"),  # BOM for Excel compatibility
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename={table}.csv"},
        )


@router.post("/import/{table}")
async def import_table(
    table: str,
    file: UploadFile = File(...),
    current_user=Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Import CSV data into a table."""
    if table not in DataCollectionBase.metadata.tables:
        raise HTTPException(404, f"表 {table} 不存在")
    if table in SKIP_TABLES:
        raise HTTPException(400, f"表 {table} 不可导入")

    try:
        content = await file.read()
        df = pd.read_csv(io.BytesIO(content))
    except Exception as e:
        raise HTTPException(400, f"CSV解析失败: {str(e)}")

    if df.empty:
        raise HTTPException(400, "CSV文件为空")

    # Get table columns
    table_obj = DataCollectionBase.metadata.tables[table]
    valid_cols = [c.name for c in table_obj.columns if c.name not in ("id", "collected_at")]

    # Filter to only valid columns
    import_cols = [c for c in df.columns if c in valid_cols]
    if not import_cols:
        raise HTTPException(400, f"CSV中没有匹配的列。期望: {valid_cols}")

    df_import = df[import_cols].copy()

    # Upsert
    count = 0
    for _, row in df_import.iterrows():
        row_dict = row.to_dict()
        # Remove NaN values
        row_dict = {k: v for k, v in row_dict.items() if pd.notna(v)}
        stmt = table_obj.insert().prefix_with("OR REPLACE").values(**row_dict)
        db.execute(stmt)
        count += 1
    db.commit()

    return {"imported": count, "columns": import_cols, "total_rows": len(df)}
