import random
import string
from decimal import Decimal
from datetime import datetime, date
from app import db
from models import Company, Account, Transaction, TransactionEntry

def generate_company_id():
    """Generate a unique 8-digit alphanumeric company ID"""
    while True:
        # Generate 8-character alphanumeric ID
        company_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        
        # Check if ID already exists
        existing = Company.query.filter_by(company_id=company_id).first()
        if not existing:
            return company_id

def create_default_chart_of_accounts(company_id):
    """Create default chart of accounts for a new company"""
    company = Company.query.get(company_id)
    if not company:
        return False
    
    default_accounts = [
        # Assets
        {'code': '1000', 'name': 'Cash', 'type': 'Asset'},
        {'code': '1100', 'name': 'Accounts Receivable', 'type': 'Asset'},
        {'code': '1200', 'name': 'Inventory', 'type': 'Asset'},
        {'code': '1500', 'name': 'Equipment', 'type': 'Asset'},
        
        # Liabilities
        {'code': '2000', 'name': 'Accounts Payable', 'type': 'Liability'},
        {'code': '2100', 'name': 'Accrued Expenses', 'type': 'Liability'},
        {'code': '2500', 'name': 'Long-term Debt', 'type': 'Liability'},
        
        # Equity
        {'code': '3000', 'name': 'Owner\'s Equity', 'type': 'Equity'},
        {'code': '3100', 'name': 'Retained Earnings', 'type': 'Equity'},
        
        # Revenue
        {'code': '4000', 'name': 'Sales Revenue', 'type': 'Revenue'},
        {'code': '4100', 'name': 'Service Revenue', 'type': 'Revenue'},
        
        # Expenses
        {'code': '5000', 'name': 'Cost of Goods Sold', 'type': 'Expense'},
        {'code': '6000', 'name': 'Operating Expenses', 'type': 'Expense'},
        {'code': '6100', 'name': 'Rent Expense', 'type': 'Expense'},
        {'code': '6200', 'name': 'Utilities Expense', 'type': 'Expense'},
        {'code': '6300', 'name': 'Office Supplies', 'type': 'Expense'},
    ]
    
    try:
        for acc in default_accounts:
            account = Account(
                company_id=company_id,
                account_code=acc['code'],
                account_name=acc['name'],
                account_type=acc['type']
            )
            db.session.add(account)
        
        db.session.commit()
        return True
    except Exception as e:
        db.session.rollback()
        print(f"Error creating default accounts: {e}")
        return False

def create_journal_entry(company_id, description, entries, transaction_date=None, reference_number=None):
    """
    Create a journal entry with multiple debit/credit entries
    entries: list of dicts with keys: account_id, debit_amount, credit_amount, description
    """
    if transaction_date is None:
        transaction_date = date.today()
    
    try:
        # Calculate total amount
        total_debits = sum(Decimal(str(entry.get('debit_amount', 0))) for entry in entries)
        total_credits = sum(Decimal(str(entry.get('credit_amount', 0))) for entry in entries)
        
        if total_debits != total_credits:
            raise ValueError("Debits must equal credits")
        
        # Create transaction
        transaction = Transaction(
            company_id=company_id,
            transaction_date=transaction_date,
            description=description,
            reference_number=reference_number,
            total_amount=total_debits,
            transaction_type='Journal Entry'
        )
        db.session.add(transaction)
        db.session.flush()  # Get transaction ID
        
        # Create transaction entries
        for entry in entries:
            trans_entry = TransactionEntry(
                transaction_id=transaction.id,
                account_id=entry['account_id'],
                debit_amount=Decimal(str(entry.get('debit_amount', 0))),
                credit_amount=Decimal(str(entry.get('credit_amount', 0))),
                description=entry.get('description', description)
            )
            db.session.add(trans_entry)
            
            # Update account balance
            account = Account.query.get(entry['account_id'])
            if account:
                if account.account_type in ['Asset', 'Expense']:
                    # Debit increases assets and expenses
                    account.balance += Decimal(str(entry.get('debit_amount', 0))) - Decimal(str(entry.get('credit_amount', 0)))
                else:
                    # Credit increases liabilities, equity, and revenue
                    account.balance += Decimal(str(entry.get('credit_amount', 0))) - Decimal(str(entry.get('debit_amount', 0)))
        
        db.session.commit()
        return transaction.id
    
    except Exception as e:
        db.session.rollback()
        raise e

def calculate_trial_balance(company_id):
    """Calculate trial balance for a company"""
    accounts = Account.query.filter_by(company_id=company_id, is_active=True).all()
    
    trial_balance = []
    total_debits = Decimal('0')
    total_credits = Decimal('0')
    
    for account in accounts:
        balance = account.balance or Decimal('0')
        
        if account.account_type in ['Asset', 'Expense']:
            if balance >= 0:
                debit_balance = balance
                credit_balance = Decimal('0')
            else:
                debit_balance = Decimal('0')
                credit_balance = abs(balance)
        else:  # Liability, Equity, Revenue
            if balance >= 0:
                debit_balance = Decimal('0')
                credit_balance = balance
            else:
                debit_balance = abs(balance)
                credit_balance = Decimal('0')
        
        total_debits += debit_balance
        total_credits += credit_balance
        
        trial_balance.append({
            'account': account,
            'debit_balance': debit_balance,
            'credit_balance': credit_balance
        })
    
    return {
        'accounts': trial_balance,
        'total_debits': total_debits,
        'total_credits': total_credits,
        'is_balanced': total_debits == total_credits
    }

def calculate_financial_statements(company_id):
    """Calculate P&L and Balance Sheet for a company"""
    accounts = Account.query.filter_by(company_id=company_id, is_active=True).all()
    
    # Initialize statement data
    income_statement = {
        'revenue': [],
        'expenses': [],
        'total_revenue': Decimal('0'),
        'total_expenses': Decimal('0'),
        'net_income': Decimal('0')
    }
    
    balance_sheet = {
        'assets': [],
        'liabilities': [],
        'equity': [],
        'total_assets': Decimal('0'),
        'total_liabilities': Decimal('0'),
        'total_equity': Decimal('0')
    }
    
    for account in accounts:
        balance = account.balance or Decimal('0')
        
        if account.account_type == 'Revenue':
            income_statement['revenue'].append({
                'account': account,
                'amount': balance
            })
            income_statement['total_revenue'] += balance
            
        elif account.account_type == 'Expense':
            income_statement['expenses'].append({
                'account': account,
                'amount': balance
            })
            income_statement['total_expenses'] += balance
            
        elif account.account_type == 'Asset':
            balance_sheet['assets'].append({
                'account': account,
                'amount': balance
            })
            balance_sheet['total_assets'] += balance
            
        elif account.account_type == 'Liability':
            balance_sheet['liabilities'].append({
                'account': account,
                'amount': balance
            })
            balance_sheet['total_liabilities'] += balance
            
        elif account.account_type == 'Equity':
            balance_sheet['equity'].append({
                'account': account,
                'amount': balance
            })
            balance_sheet['total_equity'] += balance
    
    income_statement['net_income'] = income_statement['total_revenue'] - income_statement['total_expenses']
    
    return {
        'income_statement': income_statement,
        'balance_sheet': balance_sheet
    }
