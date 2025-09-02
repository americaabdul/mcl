from app import db
from datetime import datetime
from decimal import Decimal
import uuid

class Company(db.Model):
    __tablename__ = 'companies'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.String(8), unique=True, nullable=False)
    name = db.Column(db.String(255), nullable=False)
    address = db.Column(db.Text)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    tax_id = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    accounts = db.relationship('Account', backref='company', lazy=True, cascade='all, delete-orphan')
    invoices = db.relationship('Invoice', backref='company', lazy=True, cascade='all, delete-orphan')
    expenses = db.relationship('Expense', backref='company', lazy=True, cascade='all, delete-orphan')
    transactions = db.relationship('Transaction', backref='company', lazy=True, cascade='all, delete-orphan')

class Account(db.Model):
    __tablename__ = 'accounts'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    account_code = db.Column(db.String(20), nullable=False)
    account_name = db.Column(db.String(255), nullable=False)
    account_type = db.Column(db.String(50), nullable=False)  # Asset, Liability, Equity, Revenue, Expense
    parent_id = db.Column(db.Integer, db.ForeignKey('accounts.id'))
    balance = db.Column(db.Numeric(15, 2), default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Self-referential relationship for account hierarchy
    children = db.relationship('Account', backref=db.backref('parent', remote_side=[id]))
    
    __table_args__ = (db.UniqueConstraint('company_id', 'account_code'),)

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    transaction_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=False)
    reference_number = db.Column(db.String(50))
    total_amount = db.Column(db.Numeric(15, 2), nullable=False)
    transaction_type = db.Column(db.String(50))  # Invoice, Expense, Transfer, etc.
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    entries = db.relationship('TransactionEntry', backref='transaction', lazy=True, cascade='all, delete-orphan')

class TransactionEntry(db.Model):
    __tablename__ = 'transaction_entries'
    
    id = db.Column(db.Integer, primary_key=True)
    transaction_id = db.Column(db.Integer, db.ForeignKey('transactions.id'), nullable=False)
    account_id = db.Column(db.Integer, db.ForeignKey('accounts.id'), nullable=False)
    debit_amount = db.Column(db.Numeric(15, 2), default=0)
    credit_amount = db.Column(db.Numeric(15, 2), default=0)
    description = db.Column(db.Text)
    
    # Relationship
    account = db.relationship('Account', backref='transaction_entries')

class Invoice(db.Model):
    __tablename__ = 'invoices'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    invoice_number = db.Column(db.String(50), nullable=False)
    customer_name = db.Column(db.String(255), nullable=False)
    customer_email = db.Column(db.String(120))
    invoice_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    subtotal = db.Column(db.Numeric(15, 2), nullable=False)
    tax_amount = db.Column(db.Numeric(15, 2), default=0)
    total_amount = db.Column(db.Numeric(15, 2), nullable=False)
    status = db.Column(db.String(20), default='Draft')  # Draft, Sent, Paid, Overdue
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    items = db.relationship('InvoiceItem', backref='invoice', lazy=True, cascade='all, delete-orphan')
    
    __table_args__ = (db.UniqueConstraint('company_id', 'invoice_number'),)

class InvoiceItem(db.Model):
    __tablename__ = 'invoice_items'
    
    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id'), nullable=False)
    description = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Numeric(10, 2), nullable=False)
    unit_price = db.Column(db.Numeric(15, 2), nullable=False)
    total_price = db.Column(db.Numeric(15, 2), nullable=False)

class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    expense_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=False)
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    vendor = db.Column(db.String(255))
    receipt_number = db.Column(db.String(50))
    payment_method = db.Column(db.String(50))
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Paid
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class InterCompanyTransfer(db.Model):
    __tablename__ = 'inter_company_transfers'
    
    id = db.Column(db.Integer, primary_key=True)
    from_company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    to_company_id = db.Column(db.Integer, db.ForeignKey('companies.id'), nullable=False)
    amount = db.Column(db.Numeric(15, 2), nullable=False)
    description = db.Column(db.Text, nullable=False)
    transfer_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Completed
    approval_required = db.Column(db.Boolean, default=False)
    approved_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    from_company = db.relationship('Company', foreign_keys=[from_company_id])
    to_company = db.relationship('Company', foreign_keys=[to_company_id])
