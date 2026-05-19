"""
modules/routes/api.py

REST API Blueprint — all endpoints prefixed with /api/

Endpoints:
    POST   /api/register          — Register a new identity
    GET    /api/stats             — Aggregate dashboard statistics
    GET    /api/verifications     — Paginated verification list
    GET    /api/blockchain        — Full blockchain JSON
    GET    /api/blockchain/validate — Chain integrity check
    GET    /api/verify/<id_number>  — Lookup by ID number
"""

import os
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename

from modules.models import db, User, VerificationRecord, BlockRecord
from modules.services.ai_service import run_verification, detect_duplicate
from modules.services import blockchain_service as bc_svc

api_bp = Blueprint("api", __name__, url_prefix="/api")


# ── Helpers ────────────────────────────────────────────────────────────────────

def _allowed_file(filename: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


# ── Routes ─────────────────────────────────────────────────────────────────────

@api_bp.route("/register", methods=["POST"])
def register():
    """
    Register a new identity.

    Form data:
        name      (str, required)
        id_number (str, required)
        image     (file, optional)

    Returns:
        201 JSON with verification result on success.
        400/409/500 on error.
    """
    name      = request.form.get("name", "").strip()
    id_number = request.form.get("id_number", "").strip()

    if not name or not id_number:
        return jsonify({"error": "Name and ID number are required."}), 400

    # Duplicate check before inserting
    if detect_duplicate(id_number):
        return jsonify({
            "error": "This ID number is already registered in the system.",
            "status": "Rejected",
            "risk_level": "Critical",
        }), 409

    # Handle optional image upload
    image_rel_path = None
    if "image" in request.files:
        file = request.files["image"]
        if file and file.filename and _allowed_file(file.filename):
            filename     = secure_filename(f"{id_number}_{file.filename}")
            upload_dir   = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            file.save(os.path.join(upload_dir, filename))
            image_rel_path = f"uploads/{filename}"

    # Persist user
    user = User(
        name=name,
        id_number=id_number,
        image_path=image_rel_path,
        registered_at=datetime.now(timezone.utc),
    )
    db.session.add(user)
    db.session.commit()

    # Run AI verification
    try:
        result = run_verification(user.id)
    except Exception as exc:
        current_app.logger.error(f"Verification failed for user {user.id}: {exc}")
        return jsonify({"error": "Verification pipeline failed.", "detail": str(exc)}), 500

    return jsonify({
        "message":          "Registration and verification completed.",
        "user_id":          result["user_id"],
        "name":             result["name"],
        "confidence_score": result["confidence_score"],
        "risk_level":       result["risk_level"],
        "status":           result["status"],
        "identity_hash":    result["identity_hash"],
        "blockchain_index": result["blockchain_index"],
    }), 201


@api_bp.route("/stats", methods=["GET"])
def stats():
    """
    Return aggregate statistics for the dashboard.

    Returns:
        JSON with counts, risk distribution, AI metrics, blockchain height.
    """
    total          = User.query.count()
    verified_count = VerificationRecord.query.filter_by(status="Verified").count()
    pending_count  = VerificationRecord.query.filter_by(status="Pending").count()
    flagged_count  = VerificationRecord.query.filter_by(status="Flagged").count()
    rejected_count = VerificationRecord.query.filter_by(status="Rejected").count()

    # Risk distribution
    low_count      = VerificationRecord.query.filter_by(risk_level="Low").count()
    medium_count   = VerificationRecord.query.filter_by(risk_level="Medium").count()
    high_count     = VerificationRecord.query.filter_by(risk_level="High").count()
    critical_count = VerificationRecord.query.filter_by(risk_level="Critical").count()

    # Average confidence (last 50 records)
    recent = (
        VerificationRecord.query
        .order_by(VerificationRecord.timestamp.desc())
        .limit(50)
        .all()
    )
    avg_confidence = (
        round(sum(r.confidence_score for r in recent) / len(recent), 2)
        if recent else 0.0
    )

    # Blockchain
    chain_valid  = bc_svc.blockchain.is_valid()
    chain_height = bc_svc.blockchain.height

    return jsonify({
        "total_users":      total,
        "verified":         verified_count,
        "pending":          pending_count,
        "flagged":          flagged_count,
        "rejected":         rejected_count,
        "risk_distribution": {
            "Low":      low_count,
            "Medium":   medium_count,
            "High":     high_count,
            "Critical": critical_count,
        },
        "avg_confidence":  avg_confidence,
        "chain_valid":     chain_valid,
        "chain_height":    chain_height,
    })


@api_bp.route("/verifications", methods=["GET"])
def verifications():
    """
    Return a paginated list of verification records (newest first).

    Query params:
        page  (int, default=1)
        limit (int, default=10, max=50)
    """
    page  = max(1, request.args.get("page", 1, type=int))
    limit = min(50, max(1, request.args.get("limit", 10, type=int)))

    paginated = (
        VerificationRecord.query
        .order_by(VerificationRecord.timestamp.desc())
        .paginate(page=page, per_page=limit, error_out=False)
    )

    return jsonify({
        "page":          paginated.page,
        "total_pages":   paginated.pages,
        "total_records": paginated.total,
        "records":       [r.to_dict() for r in paginated.items],
    })


@api_bp.route("/blockchain", methods=["GET"])
def blockchain_data():
    """Return the complete blockchain as JSON."""
    return jsonify({
        "height": bc_svc.blockchain.height,
        "valid":  bc_svc.blockchain.is_valid(),
        "chain":  bc_svc.blockchain.get_chain(),
    })


@api_bp.route("/blockchain/validate", methods=["GET"])
def blockchain_validate():
    """Quick chain integrity check endpoint."""
    valid = bc_svc.blockchain.is_valid()
    return jsonify({
        "valid":   valid,
        "height":  bc_svc.blockchain.height,
        "message": "Chain is intact." if valid else "⚠ Chain integrity violation detected!",
    })


@api_bp.route("/verify/<string:id_number>", methods=["GET"])
def verify_by_id(id_number: str):
    """
    Look up the latest verification record for a given ID number.

    Args:
        id_number: The government ID string to look up.

    Returns:
        JSON with verification details or 404.
    """
    user = User.query.filter_by(id_number=id_number.strip()).first()
    if not user:
        return jsonify({"error": "No record found for the given ID number."}), 404

    record = (
        VerificationRecord.query
        .filter_by(user_id=user.id)
        .order_by(VerificationRecord.timestamp.desc())
        .first()
    )
    if not record:
        return jsonify({"error": "User exists but has no verification record."}), 404

    return jsonify(record.to_dict())
