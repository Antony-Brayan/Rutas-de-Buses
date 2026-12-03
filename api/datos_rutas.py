"""Rutas y paraderos de ejemplo (coordenadas aproximadas en Lima, solo para el MVP)."""

RUTAS = {
    "B3": {
        "id": "B3",
        "nombre": "Bus B3 - Av. Arequipa",
        "origen": "Centro de Lima",
        "destino": "Miraflores",
        "color": "#2563eb",
        "paraderos": [
            {"nombre": "Plaza Grau", "lat": -12.0577, "lng": -77.0365},
            {"nombre": "Av. Arequipa / Av. 28 de Julio", "lat": -12.0660, "lng": -77.0355},
            {"nombre": "Av. Arequipa / Av. Canevaro", "lat": -12.0790, "lng": -77.0350},
            {"nombre": "Av. Arequipa / Av. Javier Prado", "lat": -12.0910, "lng": -77.0345},
            {"nombre": "Av. Arequipa / Av. Aramburú", "lat": -12.1000, "lng": -77.0330},
            {"nombre": "Av. Arequipa / Av. Angamos", "lat": -12.1120, "lng": -77.0320},
            {"nombre": "Óvalo de Miraflores", "lat": -12.1195, "lng": -77.0300},
        ],
    },
    "C7": {
        "id": "C7",
        "nombre": "Bus C7 - Av. Brasil",
        "origen": "Plaza Bolognesi",
        "destino": "Magdalena del Mar",
        "color": "#16a34a",
        "paraderos": [
            {"nombre": "Plaza Bolognesi", "lat": -12.0610, "lng": -77.0430},
            {"nombre": "Av. Brasil / Hospital del Niño", "lat": -12.0680, "lng": -77.0460},
            {"nombre": "Av. Brasil / Av. Pershing", "lat": -12.0790, "lng": -77.0520},
            {"nombre": "Av. Brasil / Av. Javier Prado", "lat": -12.0880, "lng": -77.0570},
            {"nombre": "Av. Brasil / Plaza Brasil", "lat": -12.0950, "lng": -77.0620},
            {"nombre": "Magdalena - Av. Sucre", "lat": -12.0990, "lng": -77.0690},
        ],
    },
    "A1": {
        "id": "A1",
        "nombre": "Bus A1 - Av. Javier Prado",
        "origen": "La Molina",
        "destino": "San Isidro",
        "color": "#ea580c",
        "paraderos": [
            {"nombre": "Ovalo La Molina", "lat": -12.0760, "lng": -76.9530},
            {"nombre": "Javier Prado / Av. La Molina", "lat": -12.0820, "lng": -76.9700},
            {"nombre": "Javier Prado / Jockey Plaza", "lat": -12.0860, "lng": -76.9770},
            {"nombre": "Javier Prado / Av. Aviación", "lat": -12.0880, "lng": -77.0030},
            {"nombre": "Javier Prado / Vía Expresa", "lat": -12.0905, "lng": -77.0280},
            {"nombre": "San Isidro - Av. Camino Real", "lat": -12.0930, "lng": -77.0390},
        ],
    },
}
