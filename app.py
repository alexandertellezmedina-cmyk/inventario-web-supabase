import os
from functools import wraps
from flask import Flask, redirect, render_template, request, session, url_for
import psycopg
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "cambia-esto-en-render")

APP_USER = os.getenv("APP_USER", "admin")
APP_PASSWORD = os.getenv("APP_PASSWORD", "1234")


def get_conn():
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("Falta DATABASE_URL en las variables de entorno.")
    return psycopg.connect(db_url)


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        clave = request.form.get("clave", "")
        if usuario == APP_USER and clave == APP_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("index"))
        error = "Usuario o contraseña incorrectos."
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    error = None
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        categoria = request.form.get("categoria", "").strip()
        precio = request.form.get("precio", "0").strip()
        stock = request.form.get("stock", "0").strip()
        stock_minimo = request.form.get("stock_minimo", "0").strip()

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO public.productos (nombre, categoria, precio, stock, stock_minimo)
                        VALUES (%s, %s, %s, %s, %s)
                        """,
                        (nombre, categoria, float(precio), int(stock), int(stock_minimo)),
                    )
                conn.commit()
            return redirect(url_for("index"))
        except Exception as e:
            error = f"No se pudo guardar: {e}"

    productos = []
    try:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, nombre, categoria, precio, stock, stock_minimo
                    FROM public.productos
                    ORDER BY id DESC
                    """
                )
                productos = cur.fetchall()
    except Exception as e:
        error = f"Error leyendo productos: {e}"

    return render_template("index.html", productos=productos, error=error)


@app.route("/eliminar/<int:prod_id>", methods=["POST"])
@login_required
def eliminar(prod_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM public.productos WHERE id = %s", (prod_id,))
        conn.commit()
    return redirect(url_for("index"))