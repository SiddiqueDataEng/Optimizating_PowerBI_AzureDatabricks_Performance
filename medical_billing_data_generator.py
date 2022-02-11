"""
Medical Billing Data Generator
Generates realistic healthcare billing data for Power BI performance testing
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
from faker import Faker
import uuid

fake = Faker()

class MedicalBillingDataGenerator:
    def __init__(self):
        # Medical procedure codes (CPT codes)
        self.cpt_codes = [
            '99213', '99214', '99215', '99203', '99204', '99205',  # Office visits
            '99281', '99282', '99283', '99284', '99285',  # Emergency visits
            '73721', '73722', '73723',  # MRI procedures
            '80053', '80061', '85025',  # Lab tests
            '93000', '93005', '93010',  # EKG procedures
            '36415', '36416',  # Blood draws
            '90471', '90472',  # Immunizations
        ]
        
        # Insurance companies
        self.insurance_companies = [
            'Blue Cross Blue Shield', 'Aetna', 'Cigna', 'UnitedHealth',
            'Humana', 'Kaiser Permanente', 'Anthem', 'Medicare', 'Medicaid'
        ]
        
        # Medical specialties
        self.specialties = [
            'Family Medicine', 'Internal Medicine', 'Cardiology', 'Orthopedics',
            'Dermatology', 'Radiology', 'Emergency Medicine', 'Pediatrics'
        ]
        
        # Practice locations
        self.locations = [
            'New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix',
            'Philadelphia', 'San Antonio', 'San Diego', 'Dallas', 'San Jose'
        ]

    def generate_practices(self, num_practices=6):
        """Generate practice data"""
        practices = []
        for i in range(num_practices):
            practice = {
                'practice_id': f'PRAC_{i+1:03d}',
                'practice_name': f'{fake.last_name()} Medical Group',
                'location': random.choice(self.locations),
                'specialty': random.choice(self.specialties),
                'provider_count': random.randint(3, 15)
            }
            practices.append(practice)
        return pd.DataFrame(practices)

    def generate_providers(self, practices_df):
        """Generate provider data"""
        providers = []
        for _, practice in practices_df.iterrows():
            for i in range(practice['provider_count']):
                provider = {
                    'provider_id': f"{practice['practice_id']}_PROV_{i+1:02d}",
                    'practice_id': practice['practice_id'],
                    'provider_name': f"Dr. {fake.first_name()} {fake.last_name()}",
                    'npi': fake.random_number(digits=10),
                    'specialty': practice['specialty']
                }
                providers.append(provider)
        return pd.DataFrame(providers)

    def generate_patients(self, num_patients=100000):
        """Generate patient data"""
        patients = []
        for i in range(num_patients):
            patient = {
                'patient_id': f'PAT_{i+1:06d}',
                'patient_name': fake.name(),
                'date_of_birth': fake.date_of_birth(minimum_age=0, maximum_age=100),
                'gender': random.choice(['M', 'F']),
                'insurance_company': random.choice(self.insurance_companies),
                'member_id': fake.random_number(digits=12)
            }
            patients.append(patient)
        return pd.DataFrame(patients)

    def generate_billing_records(self, practices_df, providers_df, patients_df, num_records=30000000):
        """Generate main billing records - this is the large table"""
        print(f"Generating {num_records:,} billing records...")
        
        # Generate in chunks to manage memory
        chunk_size = 100000
        chunks = []
        
        for chunk_num in range(0, num_records, chunk_size):
            current_chunk_size = min(chunk_size, num_records - chunk_num)
            print(f"Processing chunk {chunk_num//chunk_size + 1}/{(num_records-1)//chunk_size + 1}")
            
            chunk_data = []
            for i in range(current_chunk_size):
                # Random date within last 3 years
                service_date = fake.date_between(start_date='-3y', end_date='today')
                
                # Select random practice and provider
                practice = practices_df.sample(1).iloc[0]
                practice_providers = providers_df[providers_df['practice_id'] == practice['practice_id']]
                provider = practice_providers.sample(1).iloc[0]
                
                # Select random patient
                patient = patients_df.sample(1).iloc[0]
                
                # Generate billing amounts
                procedure_code = random.choice(self.cpt_codes)
                charge_amount = round(random.uniform(50, 2000), 2)
                allowed_amount = round(charge_amount * random.uniform(0.6, 0.9), 2)
                paid_amount = round(allowed_amount * random.uniform(0.8, 1.0), 2)
                
                record = {
                    'claim_id': f'CLM_{chunk_num + i + 1:08d}',
                    'practice_id': practice['practice_id'],
                    'provider_id': provider['provider_id'],
                    'patient_id': patient['patient_id'],
                    'service_date': service_date,
                    'procedure_code': procedure_code,
                    'charge_amount': charge_amount,
                    'allowed_amount': allowed_amount,
                    'paid_amount': paid_amount,
                    'adjustment_amount': round(charge_amount - allowed_amount, 2),
                    'copay_amount': round(random.uniform(0, 50), 2),
                    'deductible_amount': round(random.uniform(0, 200), 2),
                    'insurance_company': patient['insurance_company'],
                    'claim_status': random.choice(['Paid', 'Pending', 'Denied', 'Partial']),
                    'location': practice['location'],
                    'specialty': practice['specialty'],
                    'year': service_date.year,
                    'month': service_date.month,
                    'quarter': f"Q{((service_date.month-1)//3)+1}",
                    'created_timestamp': datetime.now()
                }
                chunk_data.append(record)
            
            chunks.append(pd.DataFrame(chunk_data))
        
        return pd.concat(chunks, ignore_index=True)

def main():
    generator = MedicalBillingDataGenerator()
    
    print("Generating medical billing test data...")
    
    # Create rawdata directory if it doesn't exist
    import os
    if not os.path.exists('rawdata'):
        os.makedirs('rawdata')
        print("Created rawdata directory")
    
    # Generate reference tables
    print("1. Generating practices...")
    practices_df = generator.generate_practices(6)
    practices_df.to_csv('rawdata/practices.csv', index=False)
    
    print("2. Generating providers...")
    providers_df = generator.generate_providers(practices_df)
    providers_df.to_csv('rawdata/providers.csv', index=False)
    
    print("3. Generating patients...")
    patients_df = generator.generate_patients(100000)
    patients_df.to_csv('rawdata/patients.csv', index=False)
    
    # Generate main billing table - Large dataset for performance testing
    print("4. Generating billing records...")
    # Generate 5M records for substantial testing (can scale to 30M in production)
    billing_df = generator.generate_billing_records(
        practices_df, providers_df, patients_df, num_records=5000000
    )
    
    # Save in chunks to manage file size
    chunk_size = 100000
    for i in range(0, len(billing_df), chunk_size):
        chunk = billing_df.iloc[i:i+chunk_size]
        chunk_num = i // chunk_size + 1
        chunk.to_csv(f'rawdata/billing_records_chunk_{chunk_num:03d}.csv', index=False)
        print(f"Saved chunk {chunk_num}")
    
    print("\nData generation complete!")
    print(f"Generated files:")
    print(f"- rawdata/practices.csv ({len(practices_df)} records)")
    print(f"- rawdata/providers.csv ({len(providers_df)} records)")
    print(f"- rawdata/patients.csv ({len(patients_df)} records)")
    print(f"- rawdata/billing_records_chunk_*.csv ({len(billing_df):,} total records)")

if __name__ == "__main__":
    main()