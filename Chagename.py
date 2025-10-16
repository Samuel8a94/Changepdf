import os
import re
import PyPDF2
import pdfplumber
from pathlib import Path

class RenombradorFacturas:
    def __init__(self):
        self.patrones_factura = [
            r'Factura\s*N°?\s*:?\s*([A-Z0-9\-]+)',
            r'Factura\s*No\.?\s*:?\s*([A-Z0-9\-]+)',
            r'N°?\s*Factura\s*:?\s*([A-Z0-9\-]+)',
            r'No\.?\s*Factura\s*:?\s*([A-Z0-9\-]+)',
            r'No\.?\s*Folio\s*:?\s*([A-Z0-9\-]+)',
            r'Invoice\s*No\.?\s*:?\s*([A-Z0-9\-]+)',
            r'Folio\s*([A-Z0-9\-]+)',
            r'FOLIO\s*([A-Z0-9\-]+)',
            r'FACTURA\s*([A-Z0-9\-]+)',
            r'F-\s*([0-9\-]+)',
            r'Factura\s*Electrónica\s*N°?\s*:?\s*([A-Z0-9\-]+)',
            r'NIT\s*[\d\s\-]+\s*Factura\s*No\.?\s*([A-Z0-9\-]+)'
        ]
    
    def extraer_texto_pypdf2(self, pdf_path):
        """Extrae texto usando PyPDF2"""
        try:
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                texto = ""
                for pagina in reader.pages:
                    texto += pagina.extract_text()
                return texto
        except Exception as e:
            print(f"Error con PyPDF2: {e}")
            return ""
    
    def extraer_texto_pdfplumber(self, pdf_path):
        """Extrae texto usando pdfplumber (más preciso)"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                texto = ""
                for pagina in pdf.pages:
                    texto += pagina.extract_text()
                return texto
        except Exception as e:
            print(f"Error con pdfplumber: {e}")
            return ""
    
    def buscar_numero_factura(self, texto):
        """Busca el número de factura en el texto usando múltiples patrones"""
        if not texto:
            return None
        
        texto_limpio = re.sub(r'\s+', ' ', texto)
        
        for patron in self.patrones_factura:
            coincidencias = re.findall(patron, texto_limpio, re.IGNORECASE)
            if coincidencias:
                # Tomar la primera coincidencia y limpiarla
                numero = coincidencias[0].strip()
                # Eliminar caracteres no deseados
                numero = re.sub(r'[^\w\-]', '', numero)
                return numero
        
        # Buscar patrones más genéricos
        patrones_secundarios = [
            r'\bF[A-Z]*[\-\s]*(\d+[\-\d]*)\b',
            r'\b\d{3,}[\-\d]*\b'  # Números largos que podrían ser facturas
        ]
        
        for patron in patrones_secundarios:
            coincidencias = re.findall(patron, texto_limpio)
            if coincidencias:
                # Filtrar números que parecen fechas o montos
                for num in coincidencias:
                    if len(num) >= 4 and not num.startswith('20'):  # Evitar años
                        return num
        
        return None
    
    def procesar_factura(self, pdf_path):
        """Procesa un archivo PDF y extrae el número de factura"""
        print(f"Procesando: {os.path.basename(pdf_path)}")
        
        # Intentar con pdfplumber primero (más preciso)
        texto = self.extraer_texto_pdfplumber(pdf_path)
        
        # Si no se extrajo texto, intentar con PyPDF2
        if not texto or len(texto.strip()) < 50:
            texto = self.extraer_texto_pypdf2(pdf_path)
        
        if not texto:
            print("  ❌ No se pudo extraer texto del PDF")
            return None
        
        numero_factura = self.buscar_numero_factura(texto)
        
        if numero_factura:
            print(f"  ✅ Número de factura encontrado: {numero_factura}")
            return numero_factura
        else:
            print("  ❌ No se encontró número de factura")
            # Mostrar fragmento del texto para debugging
            if len(texto) > 200:
                print(f"  Fragmento del texto: {texto[:200]}...")
            return None
    
    def renombrar_archivo(self, pdf_path, numero_factura):
        """Renombra el archivo con el número de factura"""
        directorio = os.path.dirname(pdf_path)
        nombre_original = os.path.basename(pdf_path)
        nombre_base, extension = os.path.splitext(nombre_original)
        
        # Crear nuevo nombre
        nuevo_nombre = f"F-{numero_factura}{extension}"
        nueva_ruta = os.path.join(directorio, nuevo_nombre)
        
        # Si ya existe un archivo con ese nombre, agregar un sufijo
        contador = 1
        while os.path.exists(nueva_ruta):
            nuevo_nombre = f"F-{numero_factura}_{contador}{extension}"
            nueva_ruta = os.path.join(directorio, nuevo_nombre)
            contador += 1
        
        try:
            os.rename(pdf_path, nueva_ruta)
            print(f"  🔄 Renombrado a: {nuevo_nombre}")
            return nueva_ruta
        except Exception as e:
            print(f"  ❌ Error al renombrar: {e}")
            return None
    
    def procesar_directorio(self, directorio=None):
        """Procesa todos los PDFs en un directorio"""
        if directorio is None:
            directorio = os.getcwd()
        
        if not os.path.exists(directorio):
            print(f"El directorio {directorio} no existe")
            return
        
        print(f"Buscando facturas en: {directorio}")
        print("-" * 50)
        
        archivos_procesados = 0
        archivos_renombrados = 0
        
        for archivo in os.listdir(directorio):
            if archivo.lower().endswith('.pdf'):
                ruta_completa = os.path.join(directorio, archivo)
                
                numero_factura = self.procesar_factura(ruta_completa)
                archivos_procesados += 1
                
                if numero_factura:
                    resultado = self.renombrar_archivo(ruta_completa, numero_factura)
                    if resultado:
                        archivos_renombrados += 1
                
                print()  # Línea en blanco entre archivos
        
        print("=" * 50)
        print(f"Resumen:")
        print(f"Archivos procesados: {archivos_procesados}")
        print(f"Archivos renombrados: {archivos_renombrados}")

def main():
    """Función principal"""
    print("🔄 Renombrador de Facturas PDF")
    print("=" * 40)
    
    renombrador = RenombradorFacturas()
    
    while True:
        print("\nOpciones:")
        print("1. Procesar directorio actual")
        print("2. Especificar directorio")
        print("3. Procesar archivo individual")
        print("4. Salir")
        
        opcion = input("\nSelecciona una opción (1-4): ").strip()
        
        if opcion == "1":
            renombrador.procesar_directorio()
        elif opcion == "2":
            directorio = input("Ingresa la ruta del directorio: ").strip()
            renombrador.procesar_directorio(directorio)
        elif opcion == "3":
            archivo = input("Ingresa la ruta del archivo PDF: ").strip()
            if os.path.exists(archivo) and archivo.lower().endswith('.pdf'):
                numero_factura = renombrador.procesar_factura(archivo)
                if numero_factura:
                    renombrador.renombrar_archivo(archivo, numero_factura)
            else:
                print("Archivo no válido")
        elif opcion == "4":
            print("¡Hasta luego!")
            break
        else:
            print("Opción no válida")

if __name__ == "__main__":
    main()