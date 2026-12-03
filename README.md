# ShopFast — Sistema de Recomendación de Productos para E-commerce con IA

**Autores:** Nicolas Herrera, Rodrigo Villarroel  
**Asignatura:** Arquitectura de Sistemas de IA — Duoc UC  
**Despliegue en Vivo (AWS EC2):** `http://184.194.234.154`  
**Documentación OpenAPI / Swagger:** `http://184.194.234.154/api/docs`  
**Observabilidad en Vivo (Grafana):** `http://184.194.234.154:3000`  

---

## 1. Descripción y Contexto Empresarial
Ecosistema distribuido de microservicios de Inteligencia Artificial diseñado para personalizar la experiencia de compra en un e-commerce de electrónica y tecnología (**100.000 usuarios activos mensuales**, catálogo de **50.000 productos** y **500.000 transacciones históricas**).

* **Problemática:** Vitrina estática genérica con tasa de conversión estancada entre **1,5% y 2,3%**.
* **Solución:** Motor híbrido de recomendación personalizada en tiempo real con latencia inferior al SLA de **200 ms** (validado en **< 5 ms** en inferencia directa y **0,03 ms** desde memoria caché).
* **Impacto Esperado:** Elevar la conversión a **3,5% – 4,0%** dentro de un presupuesto máximo aprobado de **USD 3.000/mes**.

---

## 2. Arquitectura y Microservicios Desplegados (AWS EC2)
La solución está orquestada mediante **Docker Compose** sobre una instancia **AWS EC2 (`us-east-1`, ID `i-0a63f37036be59c44`, IP Elástica `184.194.234.154`)** dividida en 4 contenedores aislados:

| Servicio / Contenedor | Tecnología | Puerto | Función Principal |
| :--- | :--- | :--- | :--- |
| **`web` (Gateway & Frontend)** | Nginx + HTML5/CSS3/JS | `80` | Reverse proxy (`/api/`), interfaz interactiva de tienda y trazabilidad de 4 etapas en vivo. |
| **`recommender-api` (Motor IA)** | Python 3.11, FastAPI, NumPy, Joblib | `8000` (interno) | Modelo híbrido (65% Filtrado Colaborativo + 35% Contenido + *Fallback* Cold-Start), caché *Cache-Aside* (TTL 15 min), seudonimización SHA-256 + *Salt* y Guardrails. |
| **`prometheus` (Telemetría)** | Prometheus | `9090` | Recolección de métricas (`scrape_interval: 5s`) de latencia, volumen de peticiones por origen y consumo de RAM. |
| **`grafana` (Observabilidad)** | Grafana | `3000` | Tablero en tiempo real de rendimiento, bloqueos de seguridad y memoria del microservicio. |

### Alineación: Arquitectura Objetivo (To-Be) vs. Prototipo Funcional Desplegado (MVP)
* **Arquitectura Objetivo a Escala Empresarial:** Proyecta una red profunda **Two-Tower Recommender** (PyTorch/LightFM, 1,2B de parámetros) entrenada semanalmente sobre **Amazon SageMaker** (GPU NVIDIA T4 `ml.g4dn.xlarge`), inferencia autoescalable en **AWS EKS** y caché distribuida en **Amazon DynamoDB** para soportar picos de 10.000 usuarios concurrentes.
* **Prototipo Funcional Validado en Laboratorio:** Implementa exactamente la misma arquitectura lógica híbrida (65% colaborativo + 35% contenido + *Cold-Start*), seudonimización SHA-256 + *Salt*, *Cache-Aside* y telemetría Prometheus/Grafana ejecutándose en **CPU sobre AWS EC2**, logrando latencias de **< 5 ms** sin requerir instancias GPU dedicadas durante la fase de validación.

---

## 3. Infraestructura, Costos y Alternativas Evaluadas

### Especificaciones de Infraestructura y Estimación de Costos
* **Instancia Desplegada (Prototipo):** AWS EC2 **`t3.medium`** (`us-east-1`, IP Elástica `184.194.234.154`).
* **Hardware Asignado:** **2 vCPU**, **4 GB de RAM**, almacenamiento EBS `gp3` sobre Ubuntu Server.
* **Consumo Operativo Real:** **< 450 MiB de RAM** en total entre los 4 contenedores Docker (`recommender-api` estable en **107 – 111 MiB**).
* **Costo Mensual Estimado:**
  * **Prototipo Laboratorio (EC2 `t3.medium` 24/7 + EBS + IP Elástica):** **~$35 – $40 USD/mes**.
  * **Arquitectura Objetivo Empresarial (SageMaker + EKS + DynamoDB):** **~$360 – $719,51 USD/mes** (muy por debajo del presupuesto tope de USD 3.000/mes).

### Matriz de Decisiones Arquitectónicas y Alternativas Evaluadas

| Componente | Alternativa Evaluada | Tecnología Seleccionada | Justificación Técnica y de Negocio |
| :--- | :--- | :--- | :--- |
| **Cómputo e Inferencia** | Amazon SageMaker (`ml.g4dn.xlarge`) | **AWS EC2 `t3.medium` + Docker** (MVP) / **SageMaker** (To-Be) | SageMaker se proyecta para entrenamiento GPU a escala; en laboratorio se optó por EC2 + contenedores por restricciones de AWS Learner Lab y eficiencia de costos. |
| **Orquestación** | AWS EKS / ECS (Kubernetes) | **Docker Compose** (MVP) / **EKS HPA** (To-Be) | EKS ofrece autoescalado horizontal (2 a 6 pods) en producción; Docker Compose elimina sobrecarga operativa para un equipo de 2 desarrolladores en laboratorio. |
| **Framework API** | Flask | **FastAPI (Python 3.11 + Uvicorn)** | Ejecución asíncrona nativa con latencia < 5 ms, validación estricta con Pydantic y generación automática de Swagger (`/api/docs`). |
| **Observabilidad** | Amazon CloudWatch | **Prometheus + Grafana** | *Scraping* de alta frecuencia (cada 5 segundos) y tableros personalizados en tiempo real sin costos adicionales por métricas custom. |
| **Estrategia de Inferencia** | Batch diario / Edge en navegador | **REST Síncrono + Cache-Aside (TTL 15 min)** | Reacciona en tiempo real a la navegación del usuario y reduce la latencia de consultas repetidas a ~0,03 ms. |

---

## 4. Estructura del Repositorio
```text
├── api/
│   ├── Dockerfile            # Imagen ligera multi-etapa Python 3.11-slim (usuario non-root)
│   ├── main.py               # API REST FastAPI, Guardrails, SHA-256, Cache-Aside y métricas Prometheus
│   ├── requirements.txt      # Dependencias fijadas (pinned dependencies)
│   └── train.py              # Pipeline MLOps de generación de dataset sintético y entrenamiento
├── grafana/provisioning/     # Configuración automática de datasource Prometheus
├── prometheus/               # Configuración de scraping de métricas (prometheus.yml)
├── web/index.html            # Interfaz interactiva ShopFast, trazabilidad de 4 etapas y auditoría MLOps
├── docker-compose.yml        # Orquestación de los 4 contenedores aislados
└── nginx.conf                # Configuración de API Gateway y reverse proxy
