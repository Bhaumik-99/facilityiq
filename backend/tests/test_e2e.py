from fastapi.testclient import TestClient
from app.main import app


def run_all_checks() -> None:
    with TestClient(app) as client:
        # 1. Health
        r = client.get("/api/health")
        assert r.status_code == 200, r.text
        print("HEALTH:", r.json())

        # 2. Dashboard Dec 2025 deterministic KPI check
        r = client.get("/api/dashboard/summary?period=2025-12&site=All+Sites")
        assert r.status_code == 200, r.text
        k = r.json()["kpis"]
        print(
            "DEC 2025 KPIs:",
            {
                x: k[x]
                for x in [
                    "total_complaints",
                    "resolved_complaints",
                    "open_complaints",
                    "sla_breaches",
                    "maintenance_spend_usd",
                    "maintenance_mom_pct",
                ]
            },
        )
        assert k["total_complaints"] == 142
        assert k["resolved_complaints"] == 118
        assert k["open_complaints"] == 24
        assert k["sla_breaches"] == 12
        assert abs(k["maintenance_mom_pct"] - 8.4) < 0.05

        # 3. QBR comparison
        r = client.get("/api/dashboard/qbr?current_quarter=2025-Q4&previous_quarter=2025-Q3")
        assert r.status_code == 200, r.text
        print("QBR DELTAS:", r.json()["deltas"])

        # 4. Sample Excel download -> Multi-file upload -> Validation -> Commit
        files = []
        for stype in ["complaints", "expenses", "energy"]:
            sr = client.get(f"/api/ingestion/samples/{stype}")
            assert sr.status_code == 200
            files.append(
                (
                    "files",
                    (
                        f"{stype}_jan2026.xlsx",
                        sr.content,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    ),
                )
            )
        ur = client.post("/api/ingestion/upload", files=files)
        assert ur.status_code == 200, ur.text
        batches = ur.json()["batches"]
        assert len(batches) == 3
        for b in batches:
            print(
                "VALIDATED BATCH:",
                b["filename"],
                b["dataset_type"],
                f"valid={b['valid_rows']} dup={b['duplicate_rows']} warn={b['warning_rows']} err={b['error_rows']}",
            )
            bid = b["batch_id"]
            cr = client.post(f"/api/ingestion/batches/{bid}/commit")
            assert cr.status_code == 200, cr.text

        jan_sum = client.get("/api/dashboard/summary?period=2026-01&site=All+Sites").json()
        print(
            "JAN 2026 COMMITTED KPIs:",
            jan_sum["kpis"]["total_complaints"],
            "complaints,",
            jan_sum["kpis"]["maintenance_spend_usd"],
            "USD",
        )
        assert jan_sum["kpis"]["total_complaints"] == 6  # 7 rows minus 1 duplicate

        # 5. Operations Assistant
        ar = client.post(
            "/api/agent/query",
            json={
                "question": "What were the major operational issues this month?",
                "period": "2025-12",
                "site": "All Sites",
            },
        )
        assert ar.status_code == 200, ar.text
        aj = ar.json()
        print("AGENT TOOLS:", [t["tool"] for t in aj["tool_trace"]], "EVIDENCE:", len(aj["evidence"]))
        assert "142 complaints" in aj["answer"]

        # 6. MBR & QBR Generation + Approval + PPTX & PDF export
        mbr = client.post(
            "/api/reviews/generate",
            json={"review_type": "MBR", "period": "2025-12", "site": "All Sites"},
        ).json()
        rid = mbr["review_id"]
        dec = client.post(
            f"/api/reviews/{rid}/decision",
            json={
                "status": "Approved",
                "reviewer_name": "Jane Tan",
                "reviewer_notes": "Cleared for client circulation.",
            },
        )
        assert dec.status_code == 200 and dec.json()["status"] == "Approved"

        pptx_r = client.get(f"/api/reviews/{rid}/export/pptx")
        pdf_r = client.get(f"/api/reviews/{rid}/export/pdf")
        assert pptx_r.status_code == 200 and pptx_r.content[:2] == b"PK" and len(pptx_r.content) > 40000
        assert pdf_r.status_code == 200 and pdf_r.content[:4] == b"%PDF" and len(pdf_r.content) > 25000
        print("MBR EXPORTS OK: PPTX=", len(pptx_r.content), "bytes, PDF=", len(pdf_r.content), "bytes")

        qbr_rev = client.post(
            "/api/reviews/generate",
            json={
                "review_type": "QBR",
                "current_quarter": "2025-Q4",
                "previous_quarter": "2025-Q3",
                "site": "All Sites",
            },
        ).json()
        qrid = qbr_rev["review_id"]
        q_pptx = client.get(f"/api/reviews/{qrid}/export/pptx")
        q_pdf = client.get(f"/api/reviews/{qrid}/export/pdf")
        assert q_pptx.status_code == 200 and q_pptx.content[:2] == b"PK"
        assert q_pdf.status_code == 200 and q_pdf.content[:4] == b"%PDF"
        print("QBR EXPORTS OK: PPTX=", len(q_pptx.content), "bytes, PDF=", len(q_pdf.content), "bytes")

        # 7. Alerts & Reset
        al = client.get("/api/alerts").json()["alerts"]
        assert len(al) > 0
        print("ALERTS ACTIVE:", len(al))
        rr = client.post("/api/admin/reset-demo")
        assert rr.status_code == 200
        print("ALL END-TO-END CHECKS PASSED")


if __name__ == "__main__":
    run_all_checks()
