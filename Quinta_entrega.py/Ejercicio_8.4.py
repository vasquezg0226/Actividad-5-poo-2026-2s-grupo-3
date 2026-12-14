import math
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

def formato_dinero(valor):
    #Da formato de dinero a un número, por ejemplo 1500000 -> $1,500,000.00
    return f"${valor:,.2f}"

class Empleado:
    CARGOS = ("Directivo", "Estratégico", "Operativo")
    GENEROS = ("Masculino", "Femenino")
    MIN_DIAS = 1
    MAX_DIAS = 31

    def __init__(self, nombre, apellidos, cargo, genero, salario_dia,
                 dias_trabajados, otros_ingresos, pagos_salud, aporte_pensiones):
        self.validar_texto("Nombre", nombre)
        self.validar_texto("Apellidos", apellidos)
        if cargo not in self.CARGOS:
            raise ValueError("Cargo: seleccione directivo, estratégico u operativo")
        if genero not in self.GENEROS:
            raise ValueError("Género: seleccione masculino o femenino")
        if not (self.MIN_DIAS <= dias_trabajados <= self.MAX_DIAS):
            raise ValueError(
                f"Días trabajados: debe estar entre {self.MIN_DIAS} y {self.MAX_DIAS}"
            )
        for campo, valor in (
            ("Salario por día", salario_dia),
            ("Otros ingresos", otros_ingresos),
            ("Pagos por salud", pagos_salud),
            ("Aporte pensiones", aporte_pensiones),
        ):
            self.validar_dinero(campo, valor)

        self.nombre = nombre.strip()
        self.apellidos = apellidos.strip()
        self.cargo = cargo
        self.genero = genero
        self.salario_dia = salario_dia
        self.dias_trabajados = dias_trabajados
        self.otros_ingresos = otros_ingresos
        self.pagos_salud = pagos_salud
        self.aporte_pensiones = aporte_pensiones

    @staticmethod
    def validar_texto(campo, valor):
        #Lanza ValueError si el texto está vacío o tiene números o símbolos.
        if not valor.strip():
            raise ValueError(f"{campo}: no puede estar vacío")
        if not all(c.isalpha() or c in " '-" for c in valor):
            raise ValueError(f"{campo}: debe contener solo letras (sin números ni símbolos)")

    @staticmethod
    def validar_dinero(campo, valor):
        #Lanza ValueError si el valor no es un número mayor o igual a cero.
        if not math.isfinite(valor) or valor < 0:
            raise ValueError(f"{campo}: debe ser un número mayor o igual a 0")

    def salario_mensual(self):
        #(días trabajados * sueldo por día) + otros ingresos - pagos por salud - aporte pensiones
        return (
            self.dias_trabajados * self.salario_dia
            + self.otros_ingresos
            - self.pagos_salud
            - self.aporte_pensiones
        )

class Nomina:
    def __init__(self):
        self.empleados = []

    def agregar(self, empleado):
        self.empleados.append(empleado)

    def esta_vacia(self):
        return len(self.empleados) == 0

    def total(self):
        #Suma de los salarios mensuales de todos los empleados.
        return sum(e.salario_mensual() for e in self.empleados)

class ArchivoNomina:
    NOMBRE_ARCHIVO = "Nómina.txt"

    @staticmethod
    def construir_texto(nomina):
        #Arma el contenido del archivo con los datos de cada empleado y el total.
        separador = "=" * 45
        lineas = ["NÓMINA DE LA EMPRESA", separador, ""]
        for numero, e in enumerate(nomina.empleados, start=1):
            lineas += [
                f"Empleado {numero}",
                f"  Nombre: {e.nombre}",
                f"  Apellidos: {e.apellidos}",
                f"  Cargo: {e.cargo}",
                f"  Género: {e.genero}",
                f"  Salario por día: {formato_dinero(e.salario_dia)}",
                f"  Días trabajados: {e.dias_trabajados}",
                f"  Otros ingresos: {formato_dinero(e.otros_ingresos)}",
                f"  Pagos por salud: {formato_dinero(e.pagos_salud)}",
                f"  Aporte pensiones: {formato_dinero(e.aporte_pensiones)}",
                f"  Salario mensual: {formato_dinero(e.salario_mensual())}",
                "",
            ]
        lineas += [separador, f"TOTAL DE LA NÓMINA: {formato_dinero(nomina.total())}"]
        return "\n".join(lineas) + "\n"

    @staticmethod
    def guardar(carpeta, nomina):
        #Crea Nómina.txt en la carpeta indicada y devuelve su ruta.
        ruta = os.path.join(carpeta, ArchivoNomina.NOMBRE_ARCHIVO)
        with open(ruta, "w", encoding="utf-8") as archivo:
            archivo.write(ArchivoNomina.construir_texto(nomina))
        return ruta

class VentanaAgregarEmpleado:
    def __init__(self, padre, nomina, al_agregar):
        self.nomina = nomina
        self.al_agregar = al_agregar

        self.ventana = tk.Toplevel(padre)
        self.ventana.title("Agregar empleado")
        self.ventana.resizable(False, False)
        self.ventana.transient(padre)
        self.ventana.grab_set()

        marco = ttk.Frame(self.ventana, padding=20)
        marco.grid()
        ttk.Label(
            marco, text="Agregar empleado", font=("TkDefaultFont", 14, "bold")
        ).grid(row=0, column=0, pady=(0, 15))

        zona = ttk.LabelFrame(marco, text="Datos del empleado", padding=10)
        zona.grid(row=1, column=0, sticky="ew")
        self.campos = {}

        self.crear_entrada(zona, 0, "nombre", "Nombre:")
        self.crear_entrada(zona, 1, "apellidos", "Apellidos:")

        # Cargo: lista con tres opciones
        ttk.Label(zona, text="Cargo:").grid(row=2, column=0, sticky="ne", padx=(0, 10), pady=4)
        self.lista_cargo = tk.Listbox(
            zona, height=len(Empleado.CARGOS), width=20, exportselection=False
        )
        for cargo in Empleado.CARGOS:
            self.lista_cargo.insert(tk.END, cargo)
        self.lista_cargo.grid(row=2, column=1, sticky="w", pady=4)

        # Género: casillas de verificación (solo se permite marcar una)
        ttk.Label(zona, text="Género:").grid(row=3, column=0, sticky="e", padx=(0, 10), pady=4)
        marco_genero = ttk.Frame(zona)
        marco_genero.grid(row=3, column=1, sticky="w", pady=4)
        self.var_masculino = tk.BooleanVar(value=False)
        self.var_femenino = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            marco_genero, text="Masculino", variable=self.var_masculino,
            command=lambda: self.marcar_genero("Masculino"),
        ).grid(row=0, column=0, padx=(0, 15))
        ttk.Checkbutton(
            marco_genero, text="Femenino", variable=self.var_femenino,
            command=lambda: self.marcar_genero("Femenino"),
        ).grid(row=0, column=1)

        self.crear_entrada(zona, 4, "salario_dia", "Salario por día:")

        # Días trabajados: selector numérico de 1 a 31
        ttk.Label(zona, text="Días trabajados (1-31):").grid(
            row=5, column=0, sticky="e", padx=(0, 10), pady=4
        )
        self.var_dias = tk.StringVar(value="1")
        self.spin_dias = ttk.Spinbox(
            zona, from_=Empleado.MIN_DIAS, to=Empleado.MAX_DIAS, width=5,
            textvariable=self.var_dias,
        )
        self.spin_dias.grid(row=5, column=1, sticky="w", pady=4)

        self.crear_entrada(zona, 6, "otros_ingresos", "Otros ingresos:")
        self.crear_entrada(zona, 7, "pagos_salud", "Pagos por salud:")
        self.crear_entrada(zona, 8, "aporte_pensiones", "Aporte pensiones:")

        botones = ttk.Frame(marco)
        botones.grid(row=2, column=0, pady=(12, 0))
        ttk.Button(botones, text="Agregar", command=self.agregar).grid(row=0, column=0, padx=5)
        ttk.Button(botones, text="Cerrar", command=self.ventana.destroy).grid(row=0, column=1, padx=5)

        self.mensaje = ttk.Label(marco, text="", width=50, wraplength=380)
        self.mensaje.grid(row=3, column=0, pady=(10, 0))

        self.limpiar_formulario()

    def crear_entrada(self, zona, fila, clave, etiqueta):
        ttk.Label(zona, text=etiqueta).grid(row=fila, column=0, sticky="e", padx=(0, 10), pady=4)
        entrada = ttk.Entry(zona, width=30)
        entrada.grid(row=fila, column=1, sticky="w", pady=4)
        self.campos[clave] = entrada

    def marcar_genero(self, genero):
        #Mantiene una sola casilla de género marcada a la vez.
        if genero == "Masculino" and self.var_masculino.get():
            self.var_femenino.set(False)
        elif genero == "Femenino" and self.var_femenino.get():
            self.var_masculino.set(False)

    def mostrar(self, texto, color):
        self.mensaje.configure(text=texto, foreground=color)

    def error(self, texto):
        self.mostrar(f"Error: {texto}", "red")
        messagebox.showerror("Error", texto, parent=self.ventana)

    def limpiar_formulario(self):
        for entrada in self.campos.values():
            entrada.delete(0, tk.END)
        for clave in ("otros_ingresos", "pagos_salud", "aporte_pensiones"):
            self.campos[clave].insert(0, "0")
        self.lista_cargo.selection_clear(0, tk.END)
        self.var_masculino.set(False)
        self.var_femenino.set(False)
        self.var_dias.set("1")
        self.campos["nombre"].focus()

    @staticmethod
    def leer_numero(campo, texto):
        try:
            return float(texto.strip().replace(",", "."))
        except ValueError:
            raise ValueError(f"{campo}: debe ser un número") from None

    def leer_cargo(self):
        seleccion = self.lista_cargo.curselection()
        if not seleccion:
            raise ValueError("Cargo: seleccione una opción de la lista")
        return Empleado.CARGOS[seleccion[0]]

    def leer_genero(self):
        if self.var_masculino.get() and not self.var_femenino.get():
            return "Masculino"
        if self.var_femenino.get() and not self.var_masculino.get():
            return "Femenino"
        raise ValueError("Género: marque masculino o femenino")

    def leer_dias(self):
        try:
            return int(self.var_dias.get())
        except ValueError:
            raise ValueError("Días trabajados: debe ser un número entero") from None

    def agregar(self):
        try:
            empleado = Empleado(
                self.campos["nombre"].get(),
                self.campos["apellidos"].get(),
                self.leer_cargo(),
                self.leer_genero(),
                self.leer_numero("Salario por día", self.campos["salario_dia"].get()),
                self.leer_dias(),
                self.leer_numero("Otros ingresos", self.campos["otros_ingresos"].get()),
                self.leer_numero("Pagos por salud", self.campos["pagos_salud"].get()),
                self.leer_numero("Aporte pensiones", self.campos["aporte_pensiones"].get()),
            )
        except ValueError as e:
            self.error(str(e))
            return
        self.nomina.agregar(empleado)
        self.al_agregar()
        self.limpiar_formulario()
        self.mostrar(
            f"Empleado «{empleado.nombre} {empleado.apellidos}» agregado correctamente", "green"
        )

class VentanaCalcularNomina:
    def __init__(self, padre, nomina):
        ventana = tk.Toplevel(padre)
        ventana.title("Calcular nómina")
        ventana.resizable(False, False)
        ventana.transient(padre)
        ventana.grab_set()

        marco = ttk.Frame(ventana, padding=20)
        marco.grid()
        ttk.Label(
            marco, text="Nómina de la empresa", font=("TkDefaultFont", 14, "bold")
        ).grid(row=0, column=0, columnspan=2, pady=(0, 15))

        columnas = ("nombres", "apellidos", "sueldo")
        tabla = ttk.Treeview(marco, columns=columnas, show="headings", height=10)
        for columna, titulo, ancho, ancla in (
            ("nombres", "Nombres", 170, "w"),
            ("apellidos", "Apellidos", 170, "w"),
            ("sueldo", "Sueldo mensual", 150, "e"),
        ):
            tabla.heading(columna, text=titulo)
            tabla.column(columna, width=ancho, anchor=ancla)
        barra = ttk.Scrollbar(marco, command=tabla.yview)
        tabla.configure(yscrollcommand=barra.set)
        tabla.grid(row=1, column=0)
        barra.grid(row=1, column=1, sticky="ns")

        for e in nomina.empleados:
            tabla.insert(
                "", tk.END, values=(e.nombre, e.apellidos, formato_dinero(e.salario_mensual()))
            )

        ttk.Label(
            marco,
            text=f"Total de la nómina: {formato_dinero(nomina.total())}",
            font=("TkDefaultFont", 11, "bold"),
        ).grid(row=2, column=0, columnspan=2, pady=(12, 0), sticky="e")
        ttk.Button(marco, text="Cerrar", command=ventana.destroy).grid(
            row=3, column=0, columnspan=2, pady=(12, 0)
        )

class VentanaNomina:
    def __init__(self, raiz):
        self.raiz = raiz
        self.nomina = Nomina()
        raiz.title("Nómina de empleados")
        raiz.resizable(False, False)

        barra_menu = tk.Menu(raiz)
        opciones = tk.Menu(barra_menu, tearoff=False)
        opciones.add_command(label="Agregar empleado", command=self.agregar_empleado)
        opciones.add_command(label="Calcular nómina", command=self.calcular_nomina)
        opciones.add_command(label="Guardar archivo", command=self.guardar_archivo)
        barra_menu.add_cascade(label="Opciones", menu=opciones)
        raiz.configure(menu=barra_menu)

        marco = ttk.Frame(raiz, padding=30)
        marco.grid()
        ttk.Label(
            marco, text="Nómina de empleados", font=("TkDefaultFont", 14, "bold")
        ).grid(row=0, column=0, pady=(0, 10))
        ttk.Label(
            marco, text="Use el menú «Opciones» para agregar empleados,\ncalcular la nómina o guardar el archivo.",
            justify="center",
        ).grid(row=1, column=0)
        self.contador = ttk.Label(marco, text="Empleados registrados: 0")
        self.contador.grid(row=2, column=0, pady=(15, 0))
        self.mensaje = ttk.Label(marco, text="", width=55, wraplength=400, justify="center")
        self.mensaje.grid(row=3, column=0, pady=(10, 0))

    def mostrar(self, texto, color):
        self.mensaje.configure(text=texto, foreground=color)

    def error(self, texto):
        self.mostrar(f"Error: {texto}", "red")
        messagebox.showerror("Error", texto)

    def actualizar_contador(self):
        self.contador.configure(text=f"Empleados registrados: {len(self.nomina.empleados)}")

    def hay_empleados(self):
        if self.nomina.esta_vacia():
            messagebox.showinfo("Nómina", "Aún no hay empleados registrados.\nAgregue al menos uno.")
            return False
        return True

    def agregar_empleado(self):
        VentanaAgregarEmpleado(self.raiz, self.nomina, self.actualizar_contador)

    def calcular_nomina(self):
        if self.hay_empleados():
            VentanaCalcularNomina(self.raiz, self.nomina)

    def guardar_archivo(self):
        if not self.hay_empleados():
            return
        carpeta = filedialog.askdirectory(
            title=f"Seleccione la carpeta donde se guardará {ArchivoNomina.NOMBRE_ARCHIVO}"
        )
        if not carpeta:  # el usuario canceló la selección
            return
        try:
            ruta = ArchivoNomina.guardar(carpeta, self.nomina)
            self.mostrar(f"Archivo guardado correctamente en: {ruta}", "green")
        except OSError as e:
            self.error(f"No se pudo guardar el archivo: {e.strerror}")

def main():
    raiz = tk.Tk()
    VentanaNomina(raiz)
    raiz.mainloop()

if __name__ == "__main__":
    main()