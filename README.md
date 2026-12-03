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


---

## Infraestructura, Decisiones Técnicas, Testing y CI/CD

### 1. Infraestructura Desplegada en AWS (Prototipo Funcional)
* **Instancia:** AWS EC2 `t3.medium` (`us-east-1`, IP Elástica `184.194.234.154`)
* **Especificaciones:** 2 vCPU, 4 GB RAM, almacenamiento EBS `gp3` sobre Ubuntu Server
* **Consumo Operativo Validado:** < 450 MiB RAM en total para los 4 contenedores Docker (`recommender-api` estable en 107–111 MiB)
* **Costo Mensual Estimado:**
  * **Prototipo Laboratorio (EC2 `t3.medium` 24/7 + EBS + EIP):** ~$35 – $40 USD/mes
  * **Arquitectura Objetivo Empresarial (SageMaker + EKS + DynamoDB):** ~$360 – $719,51 USD/mes (muy por debajo del presupuesto tope de USD 3.000/mes)

### 2. Decisiones Arquitectónicas y Alternativas Evaluadas
* **Cómputo e Inferencia (`Amazon SageMaker` vs. `EC2 + Docker Compose`):** Se proyecta SageMaker (GPU NVIDIA T4 `ml.g4dn.xlarge` para entrenamiento batch semanal) a escala empresarial, y se implementó en EC2 con contenedores aislados para validación operativa en laboratorio.
* **Orquestación (`AWS EKS` vs. `Docker Compose`):** Se evaluó Kubernetes (EKS con HPA) para autoescalado horizontal en producción y se eligió Docker Compose para operación ágil con equipo reducido (2 desarrolladores).
* **Framework API (`FastAPI` vs. `Flask`):** Se seleccionó FastAPI (Python 3.11) frente a Flask por su soporte asíncrono nativo (`uvicorn`), latencia < 5 ms y documentación automática OpenAPI (`/api/docs`).
* **Observabilidad (`Prometheus + Grafana` vs. `Amazon CloudWatch`):** Se implementó Prometheus + Grafana por su *scraping* cada 5 segundos y tableros en tiempo real sin costos adicionales por métricas custom.

### 3. Pipeline CI/CD (Build, Test y Deploy)
1. **Control de Versiones (`GitHub`):** Código fuente y dependencias fijadas (`requirements.txt`) en rama principal `main`.
2. **Build & Test:** Construcción de imagen Docker ligera multi-etapa (`python:3.11-slim`, usuario `non-root`), ejecución automática del pipeline MLOps (`train.py` → `recommender_model.joblib`) y validación de endpoints (`/api/health` y suite `CP-01` a `CP-10`).
3. **Deploy:** Orquestación reproducible con `docker compose up -d --build`, reentrenamiento en caliente sin caída (`POST /api/v1/retrain`) y estrategia de despliegue progresivo **Canary (10% / 24h)** en producción.

### 4. Resultados de Testing Validados (10/10 Aprobados)
* **Latencia Inferencia Directa (`MODEL_INFERENCE`):** P50 = `1,8 ms` | P95 = `4,2 ms` | P99 = `4,9 ms` (SLA < 200 ms)
* **Latencia Memoria Rápida (`CACHE_HIT`, TTL 15 min):** P50 = `0,03 ms` | P95 = `0,04 ms`
* **Respaldo Cold-Start (`FALLBACK_PROVIDER`):** P50 = `1,2 ms` | P95 = `2,8 ms`
* **Calidad y Seguridad:** Precisión de afinidad `~94,6%`, `100%` cobertura de stock disponible, seudonimización irreversible `SHA-256 + Salt` (Ley N° 19.628 / N° 21.719), bloqueo preventivo HTTP 400 ante inyecciones y `0,0%` tasa de errores HTTP 5xx.
