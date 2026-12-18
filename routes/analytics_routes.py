
from flask import Blueprint, render_template


analytics_bp = Blueprint(
    "security_analytics",
    __name__
)


@analytics_bp.route("/security-analytics")
def security_analytics():

    return render_template("analytics.html")
