# Multi-Company Accounting System

## Overview

This is a Flask-based web application that provides comprehensive accounting functionality for managing multiple companies within a single system. The application supports complete financial management including chart of accounts, invoicing, expense tracking, inter-company transfers, and financial reporting. Each company operates with its own isolated data while being managed from a centralized interface.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **Flask**: Core web framework providing RESTful routing and request handling
- **SQLAlchemy**: ORM for database interactions with declarative base model pattern
- **PostgreSQL**: Primary database for persistent data storage

### Application Structure
- **Modular Design**: Separated concerns with distinct files for models, routes, utilities, and templates
- **Session-based Company Selection**: Uses Flask sessions to maintain current company context across requests
- **Database Schema**: Hierarchical account structure with support for parent-child relationships in chart of accounts

### Core Data Models
- **Company**: Central entity with unique 8-character alphanumeric identifiers
- **Account**: Hierarchical chart of accounts supporting Asset, Liability, Equity, Revenue, and Expense types
- **Transaction**: Double-entry bookkeeping with transaction entries
- **Invoice/InvoiceItem**: Customer billing with line-item support
- **Expense**: Expenditure tracking with categorization
- **InterCompanyTransfer**: Financial transfers between companies within the system

### Key Features
- **Multi-tenancy**: Complete data isolation per company while sharing application infrastructure
- **Double-entry Bookkeeping**: Maintains accounting equation balance through transaction entries
- **Financial Reporting**: Trial balance, income statement, and balance sheet generation
- **Inter-company Operations**: Transfer funds and manage relationships between companies
- **Default Account Setup**: Automatic chart of accounts creation for new companies

### Template Architecture
- **Bootstrap Dark Theme**: Modern responsive UI with consistent styling
- **Component-based Templates**: Base template with inheritance for consistent navigation and layout
- **Modal-driven Interactions**: CRUD operations through Bootstrap modals for seamless UX

## External Dependencies

### Frontend Libraries
- **Bootstrap 5.3.0**: UI framework for responsive design and components
- **Font Awesome 6.0.0**: Icon library for consistent visual elements
- **Chart.js**: Data visualization for financial charts and graphs

### Python Dependencies
- **Flask**: Web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **Werkzeug**: WSGI utilities including ProxyFix for deployment
- **psycopg2** (implied): PostgreSQL adapter for Python

### Database
- **PostgreSQL**: Production database system with connection pooling and health checks configured

### Infrastructure
- **Session Management**: Flask's built-in session handling for user state
- **Environment Configuration**: Database URL and session secrets via environment variables
- **Logging**: Python's logging module for debugging and monitoring