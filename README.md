# ShopFast — Sistema de Recomendación de Productos para E-commerce con IA

**Autores:** Nicolas Herrera, Rodrigo Villarroel  
**Asignatura:** Arquitectura de Sistemas de IA — Duoc UC  
**Despliegue en Vivo (AWS EC2):** `http://184.194.234.154`  

---

## Descripción del Proyecto
Ecosistema distribuido de microservicios de Inteligencia Artificial diseñado para personalizar la experiencia de compra en un e-commerce de electrónica y tecnología (100.000 usuarios activos mensuales, catálogo de 50.000 productos). Reemplaza las vitrinas estáticas por recomendaciones dinámicas en tiempo real con latencia inferior a **200 ms** (validado en **< 5 ms** en inferencia directa y **0,03 ms** desde caché).

## Arquitectura y Microservicios Desplegados
La solución está orquestada mediante **Docker Compose** sobre una instancia **AWS EC2 (`us-east-1`, IP Elástica `184.194.234.154`)** dividida en 4 contenedores aislados:

| Servicio / Contenedor | Tecnología | Puerto | Función Principal |
| :--- | :--- | :--- | :--- |
| **`web` (Gateway & Frontend)** | Nginx + HTML5/CSS3/JS | `80` | Reverse proxy (`/api/`), interfaz interactiva de tienda y trazabilidad de 4 etapas en vivo. |
| **`recommender-api` (Motor IA)** | Python 3.11, FastAPI, NumPy, Joblib | `8000` (interno) | Modelo híbrido (65% Filtrado Colaborativo + 35% Contenido + *Fallback* Cold-Start), caché *Cache-Aside* (TTL 15 min), seudonimización SHA-256 + *Salt* y Guardrails. |
| **`prometheus` (Telemetría)** | Prometheus | `9090` | Recolección de métricas (`scrape_interval: 5s`) de latencia, volumen de peticiones por origen y consumo de RAM. |
| **`grafana` (Observabilidad)** | Grafana | `3000` | Tablero en tiempo real de rendimiento, bloqueos de seguridad y memoria del microservicio. |

## Estructura del Repositorio
```text
├── api/
│   ├── Dockerfile            # Imagen ligera Python 3.11-slim
│   ├── main.py               # API REST FastAPI, Guardrails, SHA-256, Cache-Aside y métricas Prometheus
│   ├── requirements.txt      # Dependencias fijadas
│   └── train.py              # Pipeline MLOps de generación de dataset sintético y entrenamiento
├── grafana/provisioning/     # Configuración automática de datasource Prometheus
├── prometheus/               # Configuración de scraping de métricas (prometheus.yml)
├── web/index.html            # Interfaz de tienda ShopFast y panel de auditoría MLOps
├── docker-compose.yml        # Orquestación de los 4 servicios
└── nginx.conf                # Configuración de API Gateway y proxy inverso
