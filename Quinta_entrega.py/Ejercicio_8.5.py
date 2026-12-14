import tkinter as tk
from datetime import date, datetime
from tkinter import messagebox, ttk

FORMATO_FECHA = "%d/%m/%Y"
TEXTO_FORMATO = "dd/mm/aaaa"


def formato_dinero(valor):
    #Da formato de pesos, por ejemplo 120000 -> $120.000
    return f"${valor:,.0f}".replace(",", ".")

def texto_fecha(fecha):
    return fecha.strftime(FORMATO_FECHA)

def leer_fecha(campo, texto):
    #Convierte un texto dd/mm/aaaa en fecha. Lanza ValueError si no es válida.
    if not texto.strip():
        raise ValueError(f"{campo}: es un campo obligatorio")
    try:
        return datetime.strptime(texto.strip(), FORMATO_FECHA).date()
    except ValueError:
        raise ValueError(
            f"{campo}: ingrese una fecha válida con el formato {TEXTO_FORMATO}"
        ) from None

# Lógica del hotel
class Huesped:
    MIN_DOCUMENTO = 5
    MAX_DOCUMENTO = 12

    def __init__(self, nombre, apellidos, documento):
        self.validar_texto("Nombre", nombre)
        self.validar_texto("Apellidos", apellidos)
        self.validar_documento(documento)
        self.nombre = nombre.strip()
        self.apellidos = apellidos.strip()
        self.documento = documento.strip()

    @staticmethod
    def validar_texto(campo, valor):
        """Lanza ValueError si el texto está vacío o tiene números o símbolos."""
        if not valor.strip():
            raise ValueError(f"{campo}: es un campo obligatorio")
        if not all(c.isalpha() or c in " '-" for c in valor):
            raise ValueError(f"{campo}: debe contener solo letras (sin números ni símbolos)")

    @staticmethod
    def validar_documento(valor):
        """Lanza ValueError si el documento está vacío o no son solo dígitos."""
        valor = valor.strip()
        if not valor:
            raise ValueError("Número de documento: es un campo obligatorio")
        if not (valor.isascii() and valor.isdigit()) or not (
            Huesped.MIN_DOCUMENTO <= len(valor) <= Huesped.MAX_DOCUMENTO
        ):
            raise ValueError(
                f"Número de documento: debe tener solo dígitos "
                f"({Huesped.MIN_DOCUMENTO} a {Huesped.MAX_DOCUMENTO})"
            )

class Habitacion:
    def __init__(self, numero, precio_dia):
        self.numero = numero
        self.precio_dia = precio_dia
        self.huesped = None
        self.fecha_ingreso = None

    def esta_disponible(self):
        return self.huesped is None

    def estado(self):
        return "Disponible" if self.esta_disponible() else "No disponible"

    def ocupar(self, huesped, fecha_ingreso):
        if not self.esta_disponible():
            raise ValueError(f"La habitación {self.numero} está ocupada")
        self.huesped = huesped
        self.fecha_ingreso = fecha_ingreso

    def validar_fecha_salida(self, fecha_salida):
        """La fecha de salida debe ser mayor a la fecha de ingreso."""
        if fecha_salida <= self.fecha_ingreso:
            raise ValueError(
                "La fecha de salida debe ser mayor a la fecha de ingreso "
                f"({texto_fecha(self.fecha_ingreso)})"
            )

    def dias_alojamiento(self, fecha_salida):
        self.validar_fecha_salida(fecha_salida)
        return (fecha_salida - self.fecha_ingreso).days

    def total_a_pagar(self, fecha_salida):
        return self.dias_alojamiento(fecha_salida) * self.precio_dia

    def liberar(self):
        self.huesped = None
        self.fecha_ingreso = None

class Hotel:
    TOTAL_HABITACIONES = 10
    PRECIO_PRIMERAS = 120000  # habitaciones 1 a 5
    PRECIO_ULTIMAS = 160000   # habitaciones 6 a 10

    def __init__(self):
        mitad = self.TOTAL_HABITACIONES // 2
        self.habitaciones = [
            Habitacion(n, self.PRECIO_PRIMERAS if n <= mitad else self.PRECIO_ULTIMAS)
            for n in range(1, self.TOTAL_HABITACIONES + 1)
        ]

    @classmethod
    def leer_numero(cls, texto):
        #Convierte el texto en número de habitación. Lanza ValueError si es incorrecto.
        mensaje = (
            f"Número de habitación: ingrese un número entero "
            f"entre 1 y {cls.TOTAL_HABITACIONES}"
        )
        try:
            numero = int(texto.strip())
        except ValueError:
            raise ValueError(mensaje) from None
        if not (1 <= numero <= cls.TOTAL_HABITACIONES):
            raise ValueError(mensaje)
        return numero

    def obtener(self, numero):
        return self.habitaciones[numero - 1]

    def disponibles(self):
        return sum(h.esta_disponible() for h in self.habitaciones)

# Interfaz gráfica
class VentanaModal:
    #Base de las ventanas secundarias: modal, con mensajes de estado y errores.

    def __init__(self, padre, titulo):
        self.padre = padre
        self.ventana = tk.Toplevel(padre)
        self.ventana.title(titulo)
        self.ventana.resizable(False, False)
        self.ventana.transient(padre)
        self.ventana.protocol("WM_DELETE_WINDOW", self.cerrar)
        try:
            self.ventana.wait_visibility()
            self.ventana.grab_set()
        except tk.TclError:
            pass
        self.marco = ttk.Frame(self.ventana, padding=20)
        self.marco.grid()

    def crear_titulo(self, texto):
        ttk.Label(
            self.marco, text=texto, font=("TkDefaultFont", 14, "bold")
        ).grid(row=0, column=0, pady=(0, 12))

    def crear_mensaje(self, fila):
        self.mensaje = ttk.Label(
            self.marco, text="", width=52, wraplength=400, justify="center"
        )
        self.mensaje.grid(row=fila, column=0, pady=(10, 0))

    def mostrar(self, texto, color):
        self.mensaje.configure(text=texto, foreground=color)

    def error(self, texto):
        self.mostrar(f"Error: {texto}", "red")
        messagebox.showerror("Error", texto, parent=self.ventana)

    def cerrar(self):
        self.ventana.destroy()
        if self.padre.winfo_exists():  # devuelve el control a la ventana anterior
            try:
                self.padre.grab_set()
            except tk.TclError:
                pass

class VentanaConsultar(VentanaModal):
    #Lista las diez habitaciones y permite elegir la que se va a ocupar.

    def __init__(self, padre, hotel, al_cambiar):
        super().__init__(padre, "Consultar habitaciones")
        self.hotel = hotel
        self.al_cambiar = al_cambiar
        self.registro = None

        self.crear_titulo("Habitaciones del hotel")

        # Tabla con las habitaciones y su estado
        self.tabla = ttk.Treeview(
            self.marco, columns=("habitacion", "precio", "estado"),
            show="headings", height=Hotel.TOTAL_HABITACIONES, selectmode="browse",
        )
        for columna, titulo, ancho, ancla in (
            ("habitacion", "Habitación", 130, "w"),
            ("precio", "Precio por día", 130, "e"),
            ("estado", "Estado", 130, "center"),
        ):
            self.tabla.heading(columna, text=titulo)
            self.tabla.column(columna, width=ancho, anchor=ancla)
        self.tabla.tag_configure("libre", foreground="#1a7f37")
        self.tabla.tag_configure("ocupada", foreground="#c0392b")
        self.tabla.bind("<<TreeviewSelect>>", self.seleccionar_fila)
        self.tabla.grid(row=1, column=0)

        # Número de la habitación a ocupar
        zona = ttk.LabelFrame(self.marco, text="Habitación a ocupar", padding=10)
        zona.grid(row=2, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(zona, text="Número de habitación:").grid(row=0, column=0, padx=(0, 10))
        self.entrada = ttk.Entry(zona, width=8)
        self.entrada.grid(row=0, column=1, sticky="w")
        self.entrada.focus()

        botones = ttk.Frame(self.marco)
        botones.grid(row=3, column=0, pady=(12, 0))
        ttk.Button(botones, text="Ocupar habitación", command=self.ocupar).pack(side="left", padx=5)
        ttk.Button(botones, text="Cerrar", command=self.cerrar).pack(side="left", padx=5)

        self.crear_mensaje(4)
        self.refrescar()

    def refrescar(self):
        self.tabla.delete(*self.tabla.get_children())
        for h in self.hotel.habitaciones:
            self.tabla.insert(
                "", tk.END, iid=str(h.numero),
                values=(f"Habitación {h.numero}", formato_dinero(h.precio_dia), h.estado()),
                tags=("libre" if h.esta_disponible() else "ocupada",),
            )

    def seleccionar_fila(self, evento=None):
        seleccion = self.tabla.selection()
        if seleccion:
            self.entrada.delete(0, tk.END)
            self.entrada.insert(0, seleccion[0])

    def ocupar(self):
        try:
            numero = Hotel.leer_numero(self.entrada.get())
            habitacion = self.hotel.obtener(numero)
            if not habitacion.esta_disponible():
                raise ValueError(f"La habitación {numero} está ocupada, seleccione otra")
        except ValueError as e:
            self.error(str(e))
            return
        self.mostrar("", "black")
        self.registro = VentanaRegistro(self.ventana, habitacion, self.registrado)

    def registrado(self, habitacion):
        self.refrescar()
        self.entrada.delete(0, tk.END)
        texto = f"Huésped registrado en la habitación {habitacion.numero}"
        self.mostrar(texto, "green")
        self.al_cambiar(texto)

class VentanaRegistro(VentanaModal):
    #Formulario con la fecha de ingreso y los datos del huésped.

    CAMPOS = [
        ("fecha", f"Fecha de ingreso ({TEXTO_FORMATO}):"),
        ("nombre", "Nombre:"),
        ("apellidos", "Apellidos:"),
        ("documento", "Número de documento:"),
    ]

    def __init__(self, padre, habitacion, al_registrar):
        super().__init__(padre, "Registro de huésped")
        self.habitacion = habitacion
        self.al_registrar = al_registrar

        self.crear_titulo(f"Habitación {habitacion.numero}")
        ttk.Label(
            self.marco, text=f"Precio por día: {formato_dinero(habitacion.precio_dia)}"
        ).grid(row=1, column=0, pady=(0, 10))

        zona = ttk.LabelFrame(self.marco, text="Datos del huésped", padding=10)
        zona.grid(row=2, column=0, sticky="ew")
        self.campos = {}
        for fila, (clave, etiqueta) in enumerate(self.CAMPOS):
            ttk.Label(zona, text=etiqueta).grid(row=fila, column=0, sticky="e", padx=(0, 10), pady=4)
            entrada = ttk.Entry(zona, width=28)
            entrada.grid(row=fila, column=1, sticky="w", pady=4)
            self.campos[clave] = entrada
        self.campos["fecha"].insert(0, texto_fecha(date.today()))
        self.campos["nombre"].focus()

        botones = ttk.Frame(self.marco)
        botones.grid(row=3, column=0, pady=(12, 0))
        ttk.Button(botones, text="Registrar", command=self.registrar).pack(side="left", padx=5)
        ttk.Button(botones, text="Cancelar", command=self.cerrar).pack(side="left", padx=5)

        self.crear_mensaje(4)

    def registrar(self):
        try:
            fecha = leer_fecha("Fecha de ingreso", self.campos["fecha"].get())
            huesped = Huesped(
                self.campos["nombre"].get(),
                self.campos["apellidos"].get(),
                self.campos["documento"].get(),
            )
            self.habitacion.ocupar(huesped, fecha)
        except ValueError as e:
            self.error(str(e))
            return
        messagebox.showinfo(
            "Registro exitoso",
            f"{huesped.nombre} {huesped.apellidos} fue registrado "
            f"en la habitación {self.habitacion.numero}.",
            parent=self.ventana,
        )
        self.cerrar()
        self.al_registrar(self.habitacion)

class VentanaSalida(VentanaModal):
    #Solicita el número de la habitación que se va a entregar.

    def __init__(self, padre, hotel, al_cambiar):
        super().__init__(padre, "Salida de huéspedes")
        self.hotel = hotel
        self.al_cambiar = al_cambiar
        self.salida = None

        self.crear_titulo("Salida de huéspedes")
        zona = ttk.LabelFrame(self.marco, text="Habitación a entregar", padding=10)
        zona.grid(row=1, column=0, sticky="ew")
        ttk.Label(zona, text="Número de habitación:").grid(row=0, column=0, padx=(0, 10))
        self.entrada = ttk.Entry(zona, width=8)
        self.entrada.grid(row=0, column=1, sticky="w")
        self.entrada.focus()

        botones = ttk.Frame(self.marco)
        botones.grid(row=2, column=0, pady=(12, 0))
        ttk.Button(botones, text="Continuar", command=self.continuar).pack(side="left", padx=5)
        ttk.Button(botones, text="Cerrar", command=self.cerrar).pack(side="left", padx=5)

        self.crear_mensaje(3)

    def continuar(self):
        try:
            numero = Hotel.leer_numero(self.entrada.get())
            habitacion = self.hotel.obtener(numero)
            if habitacion.esta_disponible():
                raise ValueError(f"La habitación {numero} no está ocupada")
        except ValueError as e:
            self.error(str(e))
            return
        self.mostrar("", "black")
        self.salida = VentanaRegistrarSalida(self.ventana, habitacion, self.salida_registrada)

    def salida_registrada(self, habitacion):
        self.cerrar()
        self.al_cambiar(f"Salida registrada: la habitación {habitacion.numero} quedó disponible")

class VentanaRegistrarSalida(VentanaModal):
    #Fecha de salida, cálculo del total a pagar y registro de la salida.

    def __init__(self, padre, habitacion, al_salir):
        super().__init__(padre, "Registrar salida")
        self.habitacion = habitacion
        self.al_salir = al_salir
        self.fecha_salida = None

        self.crear_titulo(f"Habitación {habitacion.numero}")

        # Datos de la habitación y del huésped
        info = ttk.LabelFrame(self.marco, text="Datos del huésped", padding=10)
        info.grid(row=1, column=0, sticky="ew")
        h = habitacion.huesped
        for fila, (etiqueta, valor) in enumerate([
            ("Huésped:", f"{h.nombre} {h.apellidos}"),
            ("Documento:", h.documento),
            ("Fecha de ingreso:", texto_fecha(habitacion.fecha_ingreso)),
            ("Precio por día:", formato_dinero(habitacion.precio_dia)),
        ]):
            ttk.Label(info, text=etiqueta).grid(row=fila, column=0, sticky="e", padx=(0, 10), pady=2)
            ttk.Label(info, text=valor).grid(row=fila, column=1, sticky="w", pady=2)

        # Fecha de salida
        zona = ttk.LabelFrame(self.marco, text="Salida", padding=10)
        zona.grid(row=2, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(zona, text=f"Fecha de salida ({TEXTO_FORMATO}):").grid(row=0, column=0, padx=(0, 10))
        self.var_fecha = tk.StringVar(value=texto_fecha(date.today()))
        self.entrada = ttk.Entry(zona, width=14, textvariable=self.var_fecha)
        self.entrada.grid(row=0, column=1)
        ttk.Button(zona, text="Validar fecha", command=self.validar_fecha).grid(row=0, column=2, padx=(10, 0))
        self.entrada.focus()

        # Resumen del alojamiento
        resumen = ttk.LabelFrame(self.marco, text="Resumen", padding=10)
        resumen.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(resumen, text="Total de días de alojamiento:").grid(row=0, column=0, sticky="e", padx=(0, 10))
        self.lbl_dias = ttk.Label(resumen, text="-", font=("TkDefaultFont", 10, "bold"))
        self.lbl_dias.grid(row=0, column=1, sticky="w")
        ttk.Label(resumen, text="Total a pagar:").grid(row=1, column=0, sticky="e", padx=(0, 10))
        self.lbl_total = ttk.Label(resumen, text="-", font=("TkDefaultFont", 10, "bold"))
        self.lbl_total.grid(row=1, column=1, sticky="w")

        botones = ttk.Frame(self.marco)
        botones.grid(row=4, column=0, pady=(12, 0))
        self.btn_calcular = ttk.Button(botones, text="Calcular total", command=self.calcular, state="disabled")
        self.btn_calcular.pack(side="left", padx=5)
        self.btn_registrar = ttk.Button(botones, text="Registrar salida", command=self.registrar_salida, state="disabled")
        self.btn_registrar.pack(side="left", padx=5)
        ttk.Button(botones, text="Cerrar", command=self.cerrar).pack(side="left", padx=5)

        self.crear_mensaje(5)
        # Si la fecha cambia, hay que volver a validarla
        self.var_fecha.trace_add("write", lambda *_: self.reiniciar())

    def reiniciar(self):
        self.fecha_salida = None
        self.btn_calcular.configure(state="disabled")
        self.btn_registrar.configure(state="disabled")
        self.lbl_dias.configure(text="-")
        self.lbl_total.configure(text="-")
        self.mostrar("", "black")

    def validar_fecha(self):
        try:
            fecha = leer_fecha("Fecha de salida", self.var_fecha.get())
            self.habitacion.validar_fecha_salida(fecha)
        except ValueError as e:
            self.reiniciar()
            self.error(str(e))
            return
        self.fecha_salida = fecha
        self.btn_calcular.configure(state="normal")
        self.mostrar("Fecha válida. Ya puede calcular el total.", "green")

    def calcular(self):
        dias = self.habitacion.dias_alojamiento(self.fecha_salida)
        total = self.habitacion.total_a_pagar(self.fecha_salida)
        self.lbl_dias.configure(text=str(dias))
        self.lbl_total.configure(text=formato_dinero(total))
        self.btn_registrar.configure(state="normal")
        self.mostrar("Total calculado. Pulse «Registrar salida» para entregar la habitación.", "green")

    def registrar_salida(self):
        self.habitacion.liberar()
        messagebox.showinfo(
            "Salida registrada",
            f"La habitación {self.habitacion.numero} quedó disponible.",
            parent=self.ventana,
        )
        self.cerrar()
        self.al_salir(self.habitacion)


class VentanaHotel:
    #Ventana principal con el menú de opciones.

    def __init__(self, raiz):
        self.raiz = raiz
        self.hotel = Hotel()
        raiz.title("Hotel")
        raiz.resizable(False, False)

        barra_menu = tk.Menu(raiz)
        opciones = tk.Menu(barra_menu, tearoff=False)
        opciones.add_command(label="Consultar habitaciones", command=self.consultar_habitaciones)
        opciones.add_command(label="Salida de huéspedes", command=self.salida_huespedes)
        barra_menu.add_cascade(label="Opciones", menu=opciones)
        raiz.configure(menu=barra_menu)

        marco = ttk.Frame(raiz, padding=30)
        marco.grid()
        ttk.Label(marco, text="Hotel", font=("TkDefaultFont", 16, "bold")).grid(row=0, column=0, pady=(0, 10))
        ttk.Label(
            marco,
            text="Use el menú «Opciones» para consultar las habitaciones\n"
                 "y registrar el ingreso o la salida de huéspedes.",
            justify="center",
        ).grid(row=1, column=0)
        self.contador = ttk.Label(marco, text="")
        self.contador.grid(row=2, column=0, pady=(15, 0))
        self.mensaje = ttk.Label(marco, text="", width=55, wraplength=400, justify="center")
        self.mensaje.grid(row=3, column=0, pady=(10, 0))
        self.actualizar_contador()

    def actualizar_contador(self):
        self.contador.configure(
            text=f"Habitaciones disponibles: {self.hotel.disponibles()} de {Hotel.TOTAL_HABITACIONES}"
        )

    def registrar_cambio(self, texto):
        self.actualizar_contador()
        self.mensaje.configure(text=texto, foreground="green")

    def consultar_habitaciones(self):
        VentanaConsultar(self.raiz, self.hotel, self.registrar_cambio)

    def salida_huespedes(self):
        VentanaSalida(self.raiz, self.hotel, self.registrar_cambio)

def main():
    raiz = tk.Tk()
    VentanaHotel(raiz)
    raiz.mainloop()

if __name__ == "__main__":
    main()
    