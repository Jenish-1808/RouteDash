# RouteDash

> **A production-ready Route Management & Delivery Dispatch System** built with **Django, React, PostgreSQL, and OSRM** to optimize delivery operations, manage drivers, track live deliveries, and intelligently handle failed deliveries.

RouteDash simulates the workflow of a real logistics company by automating route planning, driver assignment, live delivery tracking, warehouse-based routing, route merging, and failed delivery recovery. The application follows a **Service Layer Architecture**, with complex business logic executed inside **PostgreSQL PL/pgSQL functions** for better performance and transactional consistency.

---

# ⭐ Project Highlights

* 🚚 Dynamic Route Optimization
* 📍 Live Driver Tracking & Simulation
* 🔄 Automatic Route Merging
* ❌ Failed Delivery Recovery & Retry Routes
* 🏢 Warehouse-based Route Assignment
* 📊 Live Operations Dashboard
* 🔐 JWT Authentication & Role-based Access
* ⚡ PostgreSQL Stored Procedures for Business Logic
* 🗺️ OSRM + OpenStreetMap Integration

---

# 📸 Application Screenshots

### Dashboard

![Alt text](<Dashboard.png>)

---

### Route List

![Alt text](<RouteList.png>)

---

### Route Details

![Alt text](RouteDetail.png)

---

### Driver Simulation

![Alt text](DriverView.png)

---

### Failed Deliveries

![Alt text](Failed_Deliveries.png)

---

# 🛠 Tech Stack

| Layer          | Technologies                                     |
| -------------- | ------------------------------------------------ |
| Frontend       | React, React Router, React Query, Axios, Leaflet |
| Backend        | Django, Django REST Framework                    |
| Database       | PostgreSQL, PL/pgSQL, Raw SQL                    |
| Maps & Routing | OSRM, OpenStreetMap                              |
| Authentication | JWT                                              |

---

# 🏗 Architecture

```text
                React Frontend
                       │
                       ▼
                 REST APIs (DRF)
                       │
                       ▼
                 Django Views
                       │
                       ▼
                 Service Layer
                       │
                       ▼
          PostgreSQL Functions (PL/pgSQL)
                       │
                       ▼
                 PostgreSQL Database
                       │
                       ▼
             OSRM Routing Engine
```

The backend follows a layered architecture where:

* Views handle HTTP requests and authentication.
* Services coordinate application workflows.
* PostgreSQL stored procedures execute business rules.
* The database acts as the single source of truth.

---

# 🗄 Database Design

## Main Tables

| Table              | Purpose                    |
| ------------------ | -------------------------- |
| users              | Drivers and administrators |
| routes             | Delivery routes            |
| stops              | Delivery locations         |
| warehouses         | Warehouse information      |
| driver_simulations | Live driver simulation     |
| failed_deliveries  | Failed delivery history    |

### Relationship

```text
users
  │
  ├──────────────┐
  │              │
routes      driver_simulations
  │
  ├──────────────► warehouses
  │
stops
  │
failed_deliveries
```

---

# 🚀 Core Features

### Intelligent Route Optimization

* Generates optimized stop sequences.
* Calculates shortest routes using OSRM.
* Rebuilds routes whenever delivery stops change.

---

### Automatic Route Merging

* Detects nearby planned routes.
* Merges compatible delivery requests automatically.
* Reduces travel distance and operational cost.

---

### Live Driver Operations

* Driver login and authentication.
* Real-time driver location updates.
* Active stop detection.
* Route progress tracking.

---

### Failed Delivery Management

* Retry route generation.
* Delivery lineage tracking.
* Automatic resolution of previous failed attempts.

---

### Dashboard Analytics

* Active Routes
* Planned Routes
* Completed Routes
* Failed Deliveries
* Driver Availability
* Warehouse Statistics

---

# 💡 Engineering Highlights

This project demonstrates:

* Service Layer Architecture
* REST API Development
* PostgreSQL Stored Procedures
* Raw SQL
* Route Optimization Algorithms
* Logistics Workflow Automation
* Driver Simulation Engine
* Route Merge Algorithm
* JWT Authentication
* GIS & Mapping Integration

---

# ⚙️ Getting Started

## Backend

```bash
cd backend

python -m venv venv

# Windows
venv\Scripts\activate

pip install -r requirements.txt

python manage.py migrate

python manage.py runserver
```

Execute the SQL scripts inside `backend/database/` to create stored procedures and database objects.

---

## Frontend

```bash
cd frontend

npm install

npm start
```

---

# 🔮 Future Improvements

* AI-based route optimization
* ETA prediction
* WebSocket-based live updates
* Mobile application for drivers
* Multi-warehouse optimization

---

# 🔒 Security

* Environment variables are stored in `.env` files.
* Sensitive credentials are excluded using `.gitignore`.
* JWT-based authentication secures all protected APIs.

---

## Why This Project?

Unlike a typical CRUD logistics application, RouteDash focuses on solving real-world delivery problems through route optimization, intelligent route merging, live driver simulation, and PostgreSQL-driven business logic. The project emphasizes scalable backend architecture and database-centric processing similar to enterprise logistics systems.
