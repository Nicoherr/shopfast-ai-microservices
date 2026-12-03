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
| **`web` (Gateway & Frontend)** | Nginx + HTML5/CSS3/JS | `80` | API Gateway / Reverse proxy (`/api/`), interfaz interactiva de tienda y trazabilidad de 4 etapas en vivo. |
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

## 4. Arquitectura de Seguridad, Autenticación, HTTPS y Cumplimiento

La solución implementa defensa en profundidad alineada con **OWASP API Security Top 10**, el marco **MITRE ATLAS** (seguridad en sistemas de IA) y la legislación chilena de protección de datos (**Ley N° 19.628** y **Ley N° 21.719**):

### 4.1 Cifrado en Tránsito (HTTPS / TLS 1.3) y Control de Perímetro
* **Arquitectura Objetivo (Producción con Dominio Corporativo):** Terminación **HTTPS / TLS 1.3** en **AWS Application Load Balancer (ALB) / CloudFront** con certificados gestionados vía **AWS Certificate Manager (ACM)** y redirección forzosa HTTP → HTTPS (`301`), protegidos por **AWS WAF** (mitigación DDoS, rate limiting e inspección L7).
* **Prototipo Funcional (Laboratorio EC2 por IP Elástica):** Dado que los certificados TLS públicos de CA requieren un nombre de dominio DNS registrado (no emitibles sobre direcciones IP crudas en AWS Learner Lab), el gateway **Nginx** opera sobre HTTP en el puerto `80` con aislamiento de red interna Docker (el contenedor `recommender-api` en el puerto `8000` no está expuesto a Internet, siendo accesible únicamente a través del proxy inverso Nginx) y reglas restrictivas en **AWS Security Groups**.

### 4.2 Autenticación, Autorización y Gestión de Secretos
* **Control de Acceso a APIs (OIDC / JWT & API Keys):** El diseño arquitectónico establece autenticación basada en tokens **OAuth 2.0 / JWT (RS256)** para sesiones de clientes del storefront y **API Keys / IAM Roles (mínimo privilegio)** para endpoints administrativos (`POST /api/v1/retrain`).
* **Gestión de Secretos y Cifrado en Reposo:** En producción se utiliza **AWS Secrets Manager** (rotación automática de *salts* y llaves) y **AWS KMS (AES-256)** para cifrar volúmenes EBS, buckets S3 y tablas DynamoDB. En el repositorio Git está estrictamente prohibida la inclusión de credenciales, archivos `.env` o llaves `.pem`.

### 4.3 Privacidad por Diseño y Guardrails Activos de IA
* **Seudonimización Irreversible (Ley N° 19.628 y Ley N° 21.719):** Ningún identificador personal (PII) llega al motor de inferencia ni a los registros de observabilidad; los IDs de usuario se transforman en la capa de entrada mediante hashing criptográfico **SHA-256 + Salt**.
* **Guardrails Activos (MITRE ATLAS):**
  * *Guardrail de Entrada:* Validación estricta mediante expresiones regulares y esquemas Pydantic que bloquea intentos de inyección SQL/XSS o caracteres anómalos con **HTTP 400** antes de alcanzar el modelo.
  * *Guardrail de Salida:* Filtrado determinista post-inferencia que excluye el 100% de productos sin inventario disponible (`stock == 0`).
* **Endurecimiento de Contenedores:** Ejecución del microservicio FastAPI bajo usuario sin privilegios (`non-root` `appuser`), imagen base minimalista (`python:3.11-slim`) y dependencias con versiones fijadas.

---

## 5. Pipeline CI/CD (Build, Test y Deploy)

El ciclo de vida del software y del modelo MLOps sigue un flujo automatizado y reproducible en tres etapas:

```text
[GitHub (main)] ──► [1. BUILD & LINT] ──► [2. MLOps & TEST SUITE] ──► [3. DEPLOY & VERIFY]
                     • python:3.11-slim    • train.py -> .joblib        • docker compose up -d
                     • pinned deps         • /api/health (HTTP 200)     • Canary 10% / 24h (To-Be)
                     • non-root user       • Suite CP-01 .. CP-10       • POST /api/v1/retrain
