
#Importamos la libreria de flask
from flask import Flask, render_template, redirect, request, url_for, session, flash

#importar la libreria de mysql para Flask
from flask_mysqldb import MySQL

#importamos librerias para importar un hash y comprobar que el hash coincida con la contraseña
from werkzeug.security import generate_password_hash, check_password_hash

#Creamos una insatancia del proyecto
app = Flask(__name__)
#Permite cargar las vistas cuando se modifican
app.config["TEMPLATES_AUTO_RELOAD"] = True

#Configuración de la conexion
app.config['MYSQL_HOST'] ='localhost'
app.config['MYSQL_USER'] ='root'
app.config['MYSQL_PASSWORD'] ='26102007ch'
app.config['MYSQL_DB'] ='dbflask'
app.secret_key = 'mysecretkey'

mysql = MySQL(app)


#Ruta raiz
@app.route("/")
def home():
    return render_template("login.html")

#Creamos la ruta de registro
# REGISTRO DE USUARIOS
@app.route("/registro", methods=["GET", "POST"])
def registro():

    if request.method == "POST":

        nombre = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password"]

        con = mysql.connection.cursor()

        # Comprobar si el correo ya existe
        con.execute(
            "SELECT id FROM usuarios WHERE correo = %s",
            (correo,)
        )

        if con.fetchone():
            con.close()
            flash("El correo ya está registrado")

            if session.get("rol") == "Administrador":
                return redirect(url_for("admin"))

            return redirect(url_for("registro"))

        # Determinar el rol según quién registra
        if session.get("rol") == "Administrador":

            id_rol = request.form["id_rol"]

        else:

            con.execute(
                "SELECT id_rol FROM roles WHERE nombre = %s",
                ("Usuario",)
            )

            rol = con.fetchone()

            if not rol:
                con.close()
                flash("No se encontró el rol Usuario")
                return redirect(url_for("registro"))

            id_rol = rol[0]

        # Generar hash de contraseña
        password_hash = generate_password_hash(password)

        # Insertar usuario
        con.execute("""
            INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            nombre,
            apellido_p,
            apellido_m,
            correo,
            password_hash,
            id_rol
        ))

        mysql.connection.commit()
        con.close()

        flash("El usuario fue agregado correctamente")

        if session.get("rol") == "Administrador":
            return redirect(url_for("admin"))

        return redirect(url_for("login"))

    return render_template("registro.html")

#29/10/2026
#Ruta de login para el inicio de sesión
@app.route("/login", methods = ["GET", "POST"])
def login():

    #Verificar si se enviaron los datos del formulario
    if request.method == "POST":

        #Recuperar si se enviaron los datos del formulario
        correo = request.form["correo"]
        password = request.form["password"]

        #Crear un cursor para ejecutar SQL
        cursor = mysql.connection.cursor()

        #Consulta SQL
        sql = """
            SELECT 
            usuarios.id,
            usuarios.nombre,
            usuarios.apellido_p,
            usuarios.apellido_m,
            usuarios.correo,
            usuarios.password,
            roles.nombre

            FROM usuarios
            INNER JOIN roles
            ON usuarios.id_rol = roles.id_rol
            WHERE usuarios.correo = %s
        """
        #Vamos a ejecutar la consulta pasandole como parametro el corro
        cursor.execute(sql, (correo,))

        #Recuperar el primer registro encontrado
        usuario = cursor.fetchone()

        #Cerramos el cursor
        cursor.close()

        #Vamos a comparar la contraseña con el hash generado anterioremnete al registar usuario
        if usuario and check_password_hash(usuario[5], password):

            #
            session["id_usuario"] = usuario[0]

            session["nombre"] = usuario[1]

            session["rol"] = usuario[6]

            #Si el rol es administrador lo manda a la ruta administrador sino a la de usuarios
            if session["rol"] == "Administrador":
                return redirect(url_for("admin"))
            return redirect(url_for("usuario"))
        
        return render_template(
            "login.html",
            error = "Correo o contraseña incorrectos")
    return render_template("login.html")

#30/10/2026

# PANEL DE ADMINISTRADOR
@app.route("/admin")
def admin():

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Administrador":
        return "Acceso denegado", 403

    # CONSULTAR TODOS LOS USUARIOS
    con = mysql.connection.cursor()

    con.execute("""
        SELECT usuarios.id,
        usuarios.nombre,
        usuarios.apellido_p,
        usuarios.apellido_m,
        usuarios.correo,
        roles.nombre
        FROM usuarios
        INNER JOIN roles
        ON usuarios.id_rol = roles.id_rol
    """)

    conUsuarios = con.fetchall()
    con.close()

    return render_template(
        "administrador.html",
        nombre=session["nombre"],
        listUsers=conUsuarios
    )

#Ruta de usuario
@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute("SELECT id_auto, marca, modelo, anio FROM tb_autos")
    conAutos = con.fetchall()
    con.close()

    return render_template(
        "usuarios.html",
        nombre=session["nombre"],
        listAutos=conAutos
    )



@app.route('/eliminar/<int:id>', methods=['POST'])
def eliminar(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Administrador":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute('DELETE FROM usuarios WHERE id = %s', (id,))
    mysql.connection.commit()
    con.close()

    flash("El usuario fue eliminado correctamente")
    return redirect(url_for("admin"))



@app.route('/actualizar/<int:id>', methods=['POST'])
def actualizar(id):

    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Administrador":
        return "Acceso denegado", 403

    password = request.form["password"]

    password_hash = generate_password_hash(password)

    con = mysql.connection.cursor()

    con.execute(
        "UPDATE usuarios SET password = %s WHERE id = %s",
        (password_hash, id)
    )
    mysql.connection.commit()
    con.close()

    flash("La contraseña fue actualizada correctamente")
    return redirect(url_for("admin"))



@app.route('/guardarAuto', methods=['POST'])
def guardar():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403
    
    marca = request.form['txtMarca']
    modelo= request.form['txtModelo']
    anio = request.form['txtAnio']
    print(marca, modelo, anio)

    con = mysql.connection.cursor()
    con.execute('INSERT INTO tb_autos(marca, modelo, anio) VALUES(%s, %s, %s)', (marca, modelo, anio))
    mysql.connection.commit()
    con.close()

    flash("El auto fue guardado correctamente")
    return redirect(url_for("usuario"))

@app.route('/actualizarAuto/<int:id>', methods=['POST'])
def actualizar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    marca = request.form['txtMarca'].strip()
    modelo = request.form['txtModelo'].strip()
    anio = request.form['txtAnio'].strip()

    con = mysql.connection.cursor()
    con.execute(
        'UPDATE tb_autos SET marca=%s, modelo=%s, anio=%s WHERE id_auto=%s',
        (marca, modelo, anio, id)
    )
    mysql.connection.commit()
    con.close()

    flash('Se actualizó el auto ' + marca)
    return redirect(url_for('usuario'))


@app.route('/eliminarAuto/<int:id>', methods=['POST'])
def eliminar_auto(id):
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Usuario":
        return "Acceso denegado", 403

    con = mysql.connection.cursor()
    con.execute('DELETE FROM tb_autos WHERE id_auto=%s', (id,))
    mysql.connection.commit()
    con.close()

    flash('Se eliminó el auto')
    return redirect(url_for('usuario'))

#Ruta de logOut
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

#Ejecutar el proyecto en el puerto 5000
if __name__ == "__main__":
    app.run(port=5000)
