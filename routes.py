from flask import render_template, request, redirect, url_for, flash, session, jsonify
from app import app, db
from models import Company, Account, Invoice, InvoiceItem, Expense, Transaction, TransactionEntry, InterCompanyTransfer
from utils import generate_company_id, create_default_chart_of_accounts, create_journal_entry, calculate_trial_balance, calculate_financial_statements
from datetime import datetime, date
from decimal import Decimal
import logging

@app.route('/')
def index():
    """Main entry point - company selection screen"""
    companies = Company.query.filter_by(is_active=True).all()
    return render_template('company_select.html', companies=companies)

@app.route('/select_company/<int:company_id>')
def select_company(company_id):
    """Select a company and store in session"""
    company = Company.query.get_or_404(company_id)
    session['company_id'] = company_id
    session['company_name'] = company.name
    return redirect(url_for('dashboard'))

@app.route('/dashboard')
def dashboard():
    """Company dashboard"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    company = Company.query.get_or_404(company_id)
    
    # Get dashboard statistics
    total_accounts = Account.query.filter_by(company_id=company_id, is_active=True).count()
    total_invoices = Invoice.query.filter_by(company_id=company_id).count()
    pending_invoices = Invoice.query.filter_by(company_id=company_id, status='Sent').count()
    total_expenses = Expense.query.filter_by(company_id=company_id).count()
    
    # Calculate total revenue and expenses
    accounts = Account.query.filter_by(company_id=company_id).all()
    total_revenue = sum(acc.balance or 0 for acc in accounts if acc.account_type == 'Revenue')
    total_expense_amount = sum(acc.balance or 0 for acc in accounts if acc.account_type == 'Expense')
    
    # Recent transactions
    recent_transactions = Transaction.query.filter_by(company_id=company_id)\
        .order_by(Transaction.created_at.desc()).limit(5).all()
    
    # Pending transfers
    pending_transfers_out = InterCompanyTransfer.query.filter_by(
        from_company_id=company_id, status='Pending').count()
    pending_transfers_in = InterCompanyTransfer.query.filter_by(
        to_company_id=company_id, status='Pending').count()
    
    stats = {
        'total_accounts': total_accounts,
        'total_invoices': total_invoices,
        'pending_invoices': pending_invoices,
        'total_expenses': total_expenses,
        'total_revenue': total_revenue,
        'total_expense_amount': total_expense_amount,
        'pending_transfers_out': pending_transfers_out,
        'pending_transfers_in': pending_transfers_in
    }
    
    return render_template('dashboard.html', 
                         company=company, 
                         stats=stats, 
                         recent_transactions=recent_transactions)

@app.route('/chart_of_accounts')
def chart_of_accounts():
    """Chart of accounts management"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    accounts = Account.query.filter_by(company_id=company_id)\
        .order_by(Account.account_code).all()
    
    return render_template('chart_of_accounts.html', accounts=accounts)

@app.route('/add_account', methods=['POST'])
def add_account():
    """Add new account"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    try:
        account = Account(
            company_id=company_id,
            account_code=request.form['account_code'],
            account_name=request.form['account_name'],
            account_type=request.form['account_type']
        )
        db.session.add(account)
        db.session.commit()
        flash('Account added successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding account: {str(e)}', 'error')
    
    return redirect(url_for('chart_of_accounts'))

@app.route('/invoices')
def invoices():
    """Invoice management"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    invoices = Invoice.query.filter_by(company_id=company_id)\
        .order_by(Invoice.created_at.desc()).all()
    
    return render_template('invoices.html', invoices=invoices)

@app.route('/create_invoice', methods=['GET', 'POST'])
def create_invoice():
    """Create new invoice"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        try:
            # Create invoice
            invoice = Invoice(
                company_id=company_id,
                invoice_number=request.form['invoice_number'],
                customer_name=request.form['customer_name'],
                customer_email=request.form.get('customer_email'),
                invoice_date=datetime.strptime(request.form['invoice_date'], '%Y-%m-%d').date(),
                due_date=datetime.strptime(request.form['due_date'], '%Y-%m-%d').date(),
                subtotal=Decimal(request.form['subtotal']),
                tax_amount=Decimal(request.form.get('tax_amount', '0')),
                total_amount=Decimal(request.form['total_amount']),
                status='Draft',
                notes=request.form.get('notes')
            )
            db.session.add(invoice)
            db.session.flush()
            
            # Add invoice items
            items_data = request.form.getlist('item_description[]')
            quantities = request.form.getlist('item_quantity[]')
            prices = request.form.getlist('item_price[]')
            
            for i, desc in enumerate(items_data):
                if desc.strip():
                    quantity = Decimal(quantities[i])
                    price = Decimal(prices[i])
                    item = InvoiceItem(
                        invoice_id=invoice.id,
                        description=desc,
                        quantity=quantity,
                        unit_price=price,
                        total_price=quantity * price
                    )
                    db.session.add(item)
            
            db.session.commit()
            flash('Invoice created successfully', 'success')
            return redirect(url_for('invoices'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating invoice: {str(e)}', 'error')
    
    return render_template('invoices.html', create_mode=True)

@app.route('/expenses')
def expenses():
    """Expense management"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    expenses = Expense.query.filter_by(company_id=company_id)\
        .order_by(Expense.created_at.desc()).all()
    
    return render_template('expenses.html', expenses=expenses)

@app.route('/add_expense', methods=['POST'])
def add_expense():
    """Add new expense"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    try:
        expense = Expense(
            company_id=company_id,
            expense_date=datetime.strptime(request.form['expense_date'], '%Y-%m-%d').date(),
            description=request.form['description'],
            amount=Decimal(request.form['amount']),
            category=request.form['category'],
            vendor=request.form.get('vendor'),
            receipt_number=request.form.get('receipt_number'),
            payment_method=request.form.get('payment_method', 'Cash')
        )
        db.session.add(expense)
        db.session.commit()
        flash('Expense added successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error adding expense: {str(e)}', 'error')
    
    return redirect(url_for('expenses'))

@app.route('/reports')
def reports():
    """Financial reports"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    # Calculate trial balance
    trial_balance = calculate_trial_balance(company_id)
    
    # Calculate financial statements
    statements = calculate_financial_statements(company_id)
    
    return render_template('reports.html', 
                         trial_balance=trial_balance, 
                         statements=statements)

@app.route('/transfers')
def transfers():
    """Inter-company transfers"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    # Get all transfers involving this company
    outgoing_transfers = InterCompanyTransfer.query.filter_by(from_company_id=company_id)\
        .order_by(InterCompanyTransfer.created_at.desc()).all()
    incoming_transfers = InterCompanyTransfer.query.filter_by(to_company_id=company_id)\
        .order_by(InterCompanyTransfer.created_at.desc()).all()
    
    # Get all companies for transfer form
    companies = Company.query.filter(Company.id != company_id, Company.is_active == True).all()
    
    return render_template('transfers.html', 
                         outgoing_transfers=outgoing_transfers,
                         incoming_transfers=incoming_transfers,
                         companies=companies)

@app.route('/create_transfer', methods=['POST'])
def create_transfer():
    """Create inter-company transfer"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    try:
        amount = Decimal(request.form['amount'])
        approval_required = amount > Decimal('10000')  # Require approval for transfers > $10,000
        
        transfer = InterCompanyTransfer(
            from_company_id=company_id,
            to_company_id=int(request.form['to_company_id']),
            amount=amount,
            description=request.form['description'],
            transfer_date=datetime.strptime(request.form['transfer_date'], '%Y-%m-%d').date(),
            approval_required=approval_required,
            status='Pending' if approval_required else 'Approved'
        )
        db.session.add(transfer)
        
        # If no approval required, process immediately
        if not approval_required:
            # Create journal entries for both companies
            from_cash_account = Account.query.filter_by(
                company_id=company_id, 
                account_code='1000'
            ).first()
            
            to_cash_account = Account.query.filter_by(
                company_id=transfer.to_company_id,
                account_code='1000'
            ).first()
            
            if from_cash_account and to_cash_account:
                # Debit cash for receiving company
                create_journal_entry(
                    transfer.to_company_id,
                    f"Inter-company transfer from {session.get('company_name')}",
                    [{'account_id': to_cash_account.id, 'debit_amount': amount, 'credit_amount': 0}]
                )
                
                # Credit cash for sending company
                create_journal_entry(
                    company_id,
                    f"Inter-company transfer to {Company.query.get(transfer.to_company_id).name}",
                    [{'account_id': from_cash_account.id, 'debit_amount': 0, 'credit_amount': amount}]
                )
                
                transfer.status = 'Completed'
        
        db.session.commit()
        flash('Transfer created successfully', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating transfer: {str(e)}', 'error')
    
    return redirect(url_for('transfers'))

@app.route('/approve_transfer/<int:transfer_id>')
def approve_transfer(transfer_id):
    """Approve an inter-company transfer"""
    company_id = session.get('company_id')
    if not company_id:
        return redirect(url_for('index'))
    
    transfer = InterCompanyTransfer.query.get_or_404(transfer_id)
    
    # Only allow approval if this company is the recipient
    if transfer.to_company_id != company_id:
        flash('Unauthorized to approve this transfer', 'error')
        return redirect(url_for('transfers'))
    
    try:
        transfer.status = 'Approved'
        transfer.approved_at = datetime.utcnow()
        
        # Process the transfer
        from_cash_account = Account.query.filter_by(
            company_id=transfer.from_company_id,
            account_code='1000'
        ).first()
        
        to_cash_account = Account.query.filter_by(
            company_id=company_id,
            account_code='1000'
        ).first()
        
        if from_cash_account and to_cash_account:
            # Create journal entries
            create_journal_entry(
                company_id,
                f"Inter-company transfer from {transfer.from_company.name}",
                [{'account_id': to_cash_account.id, 'debit_amount': transfer.amount, 'credit_amount': 0}]
            )
            
            create_journal_entry(
                transfer.from_company_id,
                f"Inter-company transfer to {transfer.to_company.name}",
                [{'account_id': from_cash_account.id, 'debit_amount': 0, 'credit_amount': transfer.amount}]
            )
            
            transfer.status = 'Completed'
        
        db.session.commit()
        flash('Transfer approved and processed', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error approving transfer: {str(e)}', 'error')
    
    return redirect(url_for('transfers'))

@app.route('/company_management')
def company_management():
    """Company management page"""
    companies = Company.query.all()
    return render_template('company_management.html', companies=companies)

@app.route('/create_company', methods=['POST'])
def create_company():
    """Create new company"""
    try:
        company_id = generate_company_id()
        
        company = Company(
            company_id=company_id,
            name=request.form['name'],
            address=request.form.get('address'),
            phone=request.form.get('phone'),
            email=request.form.get('email'),
            tax_id=request.form.get('tax_id')
        )
        
        db.session.add(company)
        db.session.flush()  # Get the ID
        
        # Create default chart of accounts
        if create_default_chart_of_accounts(company.id):
            db.session.commit()
            flash(f'Company created successfully with ID: {company_id}', 'success')
        else:
            db.session.rollback()
            flash('Error creating default chart of accounts', 'error')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Error creating company: {str(e)}', 'error')
    
    return redirect(url_for('company_management'))

@app.route('/delete_company/<int:company_id>')
def delete_company(company_id):
    """Delete company (soft delete)"""
    try:
        company = Company.query.get_or_404(company_id)
        company.is_active = False
        db.session.commit()
        flash('Company deactivated successfully', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error deactivating company: {str(e)}', 'error')
    
    return redirect(url_for('company_management'))

@app.route('/switch_company')
def switch_company():
    """Clear company selection and return to company select"""
    session.pop('company_id', None)
    session.pop('company_name', None)
    return redirect(url_for('index'))

@app.errorhandler(404)
def not_found_error(error):
    return render_template('base.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('base.html'), 500
