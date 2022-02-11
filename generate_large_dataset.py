"""
Large Medical Billing Dataset Generator
Optimized for generating substantial datasets for Power BI testing
"""

import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta
import sys
import os

# Set random seed for reproducibility
random.seed(42)
np.random.seed(42)

def generate_fake_data():
    """Generate fake data without external dependencies"""
    
    # Medical procedure codes (CPT codes)
    cpt_codes = [
        '99213', '99214', '99215', '99203', '99204', '99205',  # Office visits
        '99281', '99282', '99283', '99284', '99285',  # Emergency visits
        '73721', '73722', '73723',  # MRI procedures
        '80053', '80061', '85025',  # Lab tests
        '93000', '93005', '93010',  # EKG procedures
        '36415', '36416',  # Blood draws
        '90471', '90472',  # Immunizations
    ]
    
    # Insurance companies
    insurance_companies = [
        'Blue Cross Blue Shield', 'Aetna', 'Cigna', 'UnitedHealth',
        'Humana', 'Kaiser Permanente', 'Anthem', 'Medicare', 'Medicaid'
    ]
    
    # Medical specialties
    specialties = [
        'Family Medicine', 'Internal Medicine', 'Cardiology', 'Orthopedics',
        'Dermatology', 'Radiology', 'Emergency Medicine', 'Pediatrics'
    ]
    
    # Practice locations
    locations = [
        'New York', 'Los Angeles', 'Chicago', 'Houston', 'Phoenix',
        'Philadelphia', 'San Antonio', 'San Diego', 'Dallas', 'San Jose'
    ]
    
    # First and last names for fake data
    first_names = ['John', 'Jane', 'Michael', 'Sarah', 'David', 'Lisa', 'Robert', 'Mary', 'James', 'Patricia']
    last_names = ['Smith', 'Johnson', 'Williams', 'Brown', 'Jones', 'Garcia', 'Miller', 'Davis', 'Rodriguez', 'Martinez']
    
    return {
        'cpt_codes': cpt_codes,
        'insurance_companies': insurance_companies,
        'specialties': specialties,
        'locations': locations,
        'first_names': first_names,
        'last_names': last_names
    }

def generate_practices(fake_data, num_practices=6):
    """Generate practice data"""
    print(f"Generating {num_practices} practices...")
    
    practices = []
    for i in range(num_practices):
        practice = {
            'practice_id': f'PRAC_{i+1:03d}',
            'practice_name': f'{random.choice(fake_data["last_names"])} Medical Group',
            'location': random.choice(fake_data['locations']),
            'specialty': random.choice(fake_data['specialties']),
            'provider_count': random.randint(3, 15)
        }
        practices.append(practice)
    
    return pd.DataFrame(practices)

def generate_providers(practices_df, fake_data):
    """Generate provider data"""
    print("Generating providers...")
    
    providers = []
    for _, practice in practices_df.iterrows():
        for i in range(practice['provider_count']):
            provider = {
                'provider_id': f"{practice['practice_id']}_PROV_{i+1:02d}",
                'practice_id': practice['practice_id'],
                'provider_name': f"Dr. {random.choice(fake_data['first_names'])} {random.choice(fake_data['last_names'])}",
                'npi': random.randint(1000000000, 9999999999),
                'specialty': practice['specialty']
            }
            providers.append(provider)
    
    return pd.DataFrame(providers)

def generate_patients(fake_data, num_patients=100000):
    """Generate patient data"""
    print(f"Generating {num_patients:,} patients...")
    
    patients = []
    for i in range(num_patients):
        # Generate random birth date
        start_date = datetime(1920, 1, 1)
        end_date = datetime(2024, 1, 1)
        time_between = end_date - start_date
        days_between = time_between.days
        random_days = random.randrange(days_between)
        birth_date = start_date + timedelta(days=random_days)
        
        patient = {
            'patient_id': f'PAT_{i+1:06d}',
            'patient_name': f'{random.choice(fake_data["first_names"])} {random.choice(fake_data["last_names"])}',
            'date_of_birth': birth_date.strftime('%Y-%m-%d'),
            'gender': random.choice(['M', 'F']),
            'insurance_company': random.choice(fake_data['insurance_companies']),
            'member_id': random.randint(100000000000, 999999999999)
        }
        patients.append(patient)
    
    return pd.DataFrame(patients)

def generate_billing_records(practices_df, providers_df, patients_df, fake_data, num_records=5000000):
    """Generate main billing records"""
    print(f"Generating {num_records:,} billing records...")
    
    # Generate in chunks to manage memory
    chunk_size = 50000
    all_chunks = []
    
    # Pre-convert to lists for faster access
    practices_list = practices_df.to_dict('records')
    providers_list = providers_df.to_dict('records')
    patients_list = patients_df.to_dict('records')
    
    # Create provider lookup by practice
    providers_by_practice = {}
    for provider in providers_list:
        practice_id = provider['practice_id']
        if practice_id not in providers_by_practice:
            providers_by_practice[practice_id] = []
        providers_by_practice[practice_id].append(provider)
    
    for chunk_num in range(0, num_records, chunk_size):
        current_chunk_size = min(chunk_size, num_records - chunk_num)
        print(f"Processing chunk {chunk_num//chunk_size + 1}/{(num_records-1)//chunk_size + 1} ({current_chunk_size:,} records)")
        
        chunk_data = []
        for i in range(current_chunk_size):
            # Random date within last 3 years
            start_date = datetime.now() - timedelta(days=3*365)
            end_date = datetime.now()
            time_between = end_date - start_date
            days_between = time_between.days
            random_days = random.randrange(days_between)
            service_date = start_date + timedelta(days=random_days)
            
            # Select random practice and provider
            practice = random.choice(practices_list)
            provider = random.choice(providers_by_practice[practice['practice_id']])
            
            # Select random patient
            patient = random.choice(patients_list)
            
            # Generate billing amounts
            procedure_code = random.choice(fake_data['cpt_codes'])
            charge_amount = round(random.uniform(50, 2000), 2)
            allowed_amount = round(charge_amount * random.uniform(0.6, 0.9), 2)
            paid_amount = round(allowed_amount * random.uniform(0.8, 1.0), 2)
            
            record = {
                'claim_id': f'CLM_{chunk_num + i + 1:08d}',
                'practice_id': practice['practice_id'],
                'provider_id': provider['provider_id'],
                'patient_id': patient['patient_id'],
                'service_date': service_date.strftime('%Y-%m-%d'),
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
                'created_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            chunk_data.append(record)
        
        # Convert chunk to DataFrame and save
        chunk_df = pd.DataFrame(chunk_data)
        all_chunks.append(chunk_df)
        
        # Save chunk to CSV to manage memory
        chunk_filename = f'rawdata/billing_records_chunk_{chunk_num//chunk_size + 1:03d}.csv'
        chunk_df.to_csv(chunk_filename, index=False)
        print(f"Saved {chunk_filename}")
    
    # Combine all chunks
    print("Combining all chunks...")
    final_df = pd.concat(all_chunks, ignore_index=True)
    return final_df

def main():
    """Main execution function"""
    print("=" * 60)
    print("LARGE MEDICAL BILLING DATASET GENERATOR")
    print("=" * 60)
    
    start_time = datetime.now()
    
    try:
        # Create rawdata directory if it doesn't exist
        import os
        if not os.path.exists('rawdata'):
            os.makedirs('rawdata')
            print("Created rawdata directory")
        
        # Generate fake data lookup
        fake_data = generate_fake_data()
        
        # Generate reference tables
        print("\n1. Generating practices...")
        practices_df = generate_practices(fake_data, 6)
        practices_df.to_csv('rawdata/practices.csv', index=False)
        print(f"✓ Saved rawdata/practices.csv ({len(practices_df)} records)")
        
        print("\n2. Generating providers...")
        providers_df = generate_providers(practices_df, fake_data)
        providers_df.to_csv('rawdata/providers.csv', index=False)
        print(f"✓ Saved rawdata/providers.csv ({len(providers_df)} records)")
        
        print("\n3. Generating patients...")
        patients_df = generate_patients(fake_data, 100000)
        patients_df.to_csv('rawdata/patients.csv', index=False)
        print(f"✓ Saved rawdata/patients.csv ({len(patients_df):,} records)")
        
        print("\n4. Generating billing records...")
        billing_df = generate_billing_records(
            practices_df, providers_df, patients_df, fake_data, num_records=5000000
        )
        
        # Save complete billing dataset
        print("\nSaving complete billing dataset...")
        billing_df.to_csv('rawdata/medical_billing_complete.csv', index=False)
        print(f"✓ Saved rawdata/medical_billing_complete.csv ({len(billing_df):,} records)")
        
        # Generate summary statistics
        print("\n" + "=" * 60)
        print("DATASET GENERATION COMPLETED!")
        print("=" * 60)
        
        execution_time = datetime.now() - start_time
        print(f"Total execution time: {execution_time}")
        print(f"Total billing records: {len(billing_df):,}")
        print(f"Date range: {billing_df['service_date'].min()} to {billing_df['service_date'].max()}")
        print(f"Total revenue: ${billing_df['paid_amount'].sum():,.2f}")
        print(f"Average claim value: ${billing_df['paid_amount'].mean():.2f}")
        
        print("\nGenerated Files:")
        print("- rawdata/practices.csv")
        print("- rawdata/providers.csv") 
        print("- rawdata/patients.csv")
        print("- rawdata/medical_billing_complete.csv")
        print("- rawdata/billing_records_chunk_*.csv (individual chunks)")
        
        print(f"\nDataset Statistics:")
        print(f"- Practices: {len(practices_df)}")
        print(f"- Providers: {len(providers_df)}")
        print(f"- Patients: {len(patients_df):,}")
        print(f"- Billing Records: {len(billing_df):,}")
        print(f"- File Size: ~{os.path.getsize('rawdata/medical_billing_complete.csv') / (1024*1024):.1f} MB")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during generation: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\n🎉 Large dataset generation completed successfully!")
    else:
        print("\n❌ Dataset generation failed!")
        sys.exit(1)