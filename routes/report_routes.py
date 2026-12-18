
from flask import (
    Blueprint,
    jsonify,
    send_file
)

from detection.website_monitor import (
    get_monitoring_history
)

from reports.integrity_report import (
    generate_integrity_report
)


report_bp = Blueprint(
    "integrity_reports",
    __name__
)


@report_bp.route(
    "/api/monitor/report/<int:report_id>/pdf"
)
def download_integrity_report(report_id):

    try:

        records = get_monitoring_history()

        record = next(

            (

                item

                for item in records

                if str(
                    item.get(
                        "id",
                        item.get("monitoring_id")
                    )
                ) == str(report_id)

            ),

            None

        )

        if record is None:

            return jsonify({

                "status": "error",

                "message": "Monitoring record not found."

            }), 404

        pdf = generate_integrity_report(record)

        response = send_file(

            pdf,

            mimetype="application/pdf",

            as_attachment=True,

            download_name=(
                f"WEB_GUARD_AI_Integrity_{report_id}.pdf"
            ),

            max_age=0

        )

        response.headers["Cache-Control"] = "no-store"

        return response

    except Exception:

        return jsonify({

            "status": "error",

            "message": "Unable to generate integrity report."

        }), 500
