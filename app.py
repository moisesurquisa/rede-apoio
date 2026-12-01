import os
import uuid
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from database import (
    init_db, create_conversation, find_waiting_conversation,
    get_conversation, save_message, get_messages, delete_conversation,
    cleanup_old_conversations
)
from moderation import check_message

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "troque-esta-chave-no-deploy")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

init_db()


@app.before_request
def create_anonymous_identity():
    # Não pedimos nome, e-mail, matrícula ou qualquer dado pessoal.
    if "anonymous_id" not in session:
        session["anonymous_id"] = str(uuid.uuid4())


@app.get("/api/me")
def api_me():
    return jsonify({"anonymous_id": session["anonymous_id"]})


@app.route("/")
def home():
    cleanup_old_conversations()
    return render_template("index.html")


@app.route("/conversa/<role>")
def conversation_page(role):
    if role not in ("estudante", "ouvinte"):
        return redirect(url_for("home"))
    return render_template("chat.html", role=role)


@app.post("/api/start")
def api_start():
    data = request.get_json(silent=True) or {}
    role = data.get("role")
    anonymous_id = session["anonymous_id"]

    if role not in ("estudante", "ouvinte"):
        return jsonify({"error": "Opção inválida."}), 400

    session["role"] = role

    if role == "estudante":
        conversation_id = create_conversation(anonymous_id)
        session["conversation_id"] = conversation_id
        return jsonify({"status": "waiting", "conversation_id": conversation_id})

    # Ouvinte: tenta encontrar uma pessoa aguardando.
    conversation = find_waiting_conversation(anonymous_id)
    if conversation:
        session["conversation_id"] = conversation["id"]
        return jsonify({"status": "matched", "conversation_id": conversation["id"]})

    session.pop("conversation_id", None)
    return jsonify({"status": "waiting"})


@app.get("/api/seek")
def api_seek():
    """O ouvinte consulta periodicamente se existe alguém aguardando."""
    if session.get("role") != "ouvinte":
        return jsonify({"error": "Sessão inválida."}), 403

    conversation = find_waiting_conversation(session["anonymous_id"])
    if conversation:
        session["conversation_id"] = conversation["id"]
        return jsonify({"status": "matched"})
    return jsonify({"status": "waiting"})


@app.get("/api/status")
def api_status():
    conversation_id = session.get("conversation_id")
    if not conversation_id:
        return jsonify({"status": "waiting"})

    conversation = get_conversation(conversation_id)
    if not conversation:
        session.pop("conversation_id", None)
        return jsonify({"status": "closed"})

    return jsonify({"status": conversation["status"]})


def current_conversation():
    conversation_id = session.get("conversation_id")
    anonymous_id = session.get("anonymous_id")
    if not conversation_id:
        return None
    conversation = get_conversation(conversation_id)
    if not conversation:
        return None
    if anonymous_id not in (conversation["student_id"], conversation["listener_id"]):
        return None
    return conversation


@app.get("/api/messages")
def api_messages():
    conversation = current_conversation()
    if not conversation or conversation["status"] != "active":
        return jsonify({"messages": [], "status": "waiting"})
    try:
        after_id = int(request.args.get("after", 0))
    except ValueError:
        after_id = 0
    messages = get_messages(conversation["id"], after_id)
    return jsonify({"messages": messages, "status": "active"})


@app.post("/api/messages")
def api_send_message():
    conversation = current_conversation()
    if not conversation or conversation["status"] != "active":
        return jsonify({"error": "A conversa ainda não está disponível."}), 409

    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Digite uma mensagem."}), 400
    if len(message) > 1000:
        return jsonify({"error": "A mensagem deve ter no máximo 1000 caracteres."}), 400

    result = check_message(message)
    if result["kind"] == "abuse":
        return jsonify({
            "blocked": True,
            "message": "Sua mensagem não foi enviada porque contém linguagem ofensiva. "
                       "Tente escrever de maneira respeitosa."
        }), 400

    if result["kind"] == "risk":
        return jsonify({
            "risk": True,
            "message": "Percebemos que você pode estar passando por um momento muito difícil. "
                       "Este espaço oferece acolhimento entre estudantes, mas não substitui ajuda profissional. "
                       "Você pode conversar gratuitamente com o CVV pelo telefone 188 (24 horas) "
                       "ou pelo chat em cvv.org.br. Se houver perigo imediato, procure um adulto de confiança "
                       "e um serviço de emergência da sua região. Sua mensagem não foi armazenada."
        }), 200

    save_message(
        conversation["id"],
        session["anonymous_id"],
        message
    )
    return jsonify({"sent": True})


@app.post("/api/end")
def api_end():
    conversation_id = session.get("conversation_id")
    if conversation_id:
        conversation = get_conversation(conversation_id)
        if conversation and session["anonymous_id"] in (
            conversation["student_id"], conversation["listener_id"]
        ):
            delete_conversation(conversation_id)

    session.pop("conversation_id", None)
    session.pop("role", None)
    return jsonify({"ended": True})


@app.route("/sair")
def leave():
    session.pop("conversation_id", None)
    session.pop("role", None)
    return redirect(url_for("home"))


if __name__ == "__main__":
    # Codespaces encaminha a porta 5000 automaticamente.
    app.run(host="0.0.0.0", port=5000, debug=True)
