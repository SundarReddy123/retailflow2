# RetailFlow 2.0

A retail management system for chains with several branches, built with Django REST Framework and React.

## Features
- JWT login and role-based access for each branch
- Billing by barcode (typed or USB scanner), with prices and stock checked on the server
- PDF invoices and a sales dashboard
- Suppliers and purchase orders with Branch Admin approval; receiving an order adds stock
- Low-stock alerts

## Tech stack
Django, Django REST Framework, Simple JWT, ReportLab, React, Vite

## Run it locally (Windows cmd)

Backend:

    cd backend
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

Frontend, in a second terminal:

    cd frontend
    npm install
    npm run dev

Then add a shop chain, branch, user roles, products and stock in Django admin (http://127.0.0.1:8000/admin/).

## Roles

| Role | Billing | Inventory | Suppliers and orders |
|---|---|---|---|
| Owner, Head Admin | No | View | View |
| Branch Admin | No | Edit | Edit and approve |
| Manager | Yes | Edit | Edit |
| Cashier | Yes | View | No access |

## Tests

    cd backend
    python manage.py test

## Not built yet
Staff and branch screens, camera scanning, email receipts, search and filters, deployment.
