# RutaYa — MVP de la app de seguimiento de buses con IA

Producto mínimo viable de la vista del pasajero:
- Registro e inicio de sesión (contraseñas cifradas)
- Búsqueda de rutas por destino, ruta o paradero
- Mapa con la ubicación del bus en tiempo real (simulada, se actualiza cada 3 s)
- Paraderos con distancia y tiempo estimado calculado por IA (Random Forest)
- Estado del servicio por paradero: verde confirmado, amarillo pendiente, rojo cancelado

## Cómo ejecutarlo en VS Code (Windows)
1. Abrir la carpeta: File > Open Folder > bus-ia
2. Terminal: Ctrl + ñ
3. Primera vez:
       python -m venv venv
       venv\Scripts\activate
       pip install -r requirements.txt
       python entrenar_modelo.py
4. Iniciar la app:
       uvicorn api.main:app --reload
5. Abrir en el navegador: http://127.0.0.1:8000
   Panel del conductor: http://127.0.0.1:8000/conductor
   - Pasajeros: pueden registrarse con cualquier contraseña.
   - Conductores: al registrarse, la contraseña debe ser admin.
   Documentación de la API: http://127.0.0.1:8000/docs

## Estructura
- entrenar_modelo.py  → genera datos y entrena la IA (models/eta.pkl)
- api/main.py         → servidor y endpoints
- api/logica.py       → usuarios, búsqueda, simulación GPS, IA y estado del servicio
- api/datos_rutas.py  → rutas y paraderos de ejemplo (coordenadas aproximadas)
- web/index.html      → la app (pantallas del pasajero)
- web/conductor.html  → panel del conductor (pasajeros esperando por paradero)
- data/app.db         → base de datos SQLite (se crea sola)

## Limitaciones del MVP
- La posición del bus es simulada (recorre la ruta en 4 minutos para la demo).
- Los datos de entrenamiento de la IA son simulados.
- Las rutas son de ejemplo con coordenadas aproximadas.
