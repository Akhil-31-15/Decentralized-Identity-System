"""
modules/routes/views.py

HTML view Blueprint — renders Jinja2 templates for each page.
"""

from flask import Blueprint, render_template

views_bp = Blueprint("views", __name__)


@views_bp.route("/")
def dashboard():
    """Main dashboard page."""
    return render_template("dashboard.html", active_page="dashboard")


@views_bp.route("/register")
def register():
    """Identity registration form."""
    return render_template("register.html", active_page="register")


@views_bp.route("/verify")
def verify():
    """Identity verification lookup page."""
    return render_template("verify.html", active_page="verify")


@views_bp.route("/blockchain")
def blockchain():
    """Blockchain explorer page."""
    return render_template("blockchain.html", active_page="blockchain")
