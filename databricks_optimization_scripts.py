"""
Azure Databricks Optimization Scripts for Medical Billing Analytics
Comprehensive implementation for Power BI performance optimization
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
from delta.tables import DeltaTable
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MedicalBillingOptimizer:
    def __init__(self, spark_session=None):
        if spark_session:
            self.spark = spark_session
        else:
            self.spark = SparkSession.builder \
                .appName("MedicalBillingOptimization") \
                .config("spark.sql.adaptive.enabled", "true") \
                .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
                .config("spark.sql.adaptive.skewJoin.enabled", "true") \
                .config("spark.databricks.delta.optimizeWrite.enabled", "true") \
                .config("spark.databricks.delta.autoCompact.enabled", "true") \
                .getOrCreate()
    
    def create_optimized_schema(self):
        """Create optimized table schema with proper partitioning"""
        logger.info("Creating optimized table schema...")
        
        # Define schema for main billing table
        billing_schema = StructType([
            StructField("claim_id", StringType(), False),
            StructField("practice_id", StringType(), False),
            StructField("provider_id", StringType(), False),
            StructField("patient_id", StringType(), False),
            StructField("service_date", DateType(), False),
            StructField("procedure_code", StringType(), False),
            StructField("charge_amount", DecimalType(10,2), False),
            StructField("allowed_amount", DecimalType(10,2), False),
            StructField("paid_amount", DecimalType(10,2), False),
            StructField("adjustment_amount", DecimalType(10,2), True),
            StructField("copay_amount", DecimalType(10,2), True),
            StructField("deductible_amount", DecimalType(10,2), True),
            StructField("insurance_company", StringType(), True),
            StructField("claim_status", StringType(), False),
            StructField("location", StringType(), False),
            StructField("specialty", StringType(), False),
            StructField("year", IntegerType(), False),
            StructField("month", IntegerType(), False),
            StructField("quarter", StringType(), False),
            StructField("created_timestamp", TimestampType(), False)
        ])
        
        return billing_schema
    
    def migrate_to_partitioned_table(self, source_table, target_path):
        """Migrate existing table to optimized partitioned structure"""
        logger.info(f"Migrating {source_table} to partitioned structure...")
        
        # Read source data
        source_df = self.spark.table(source_table)
        
        # Add partitioning columns if they don't exist
        if "year" not in source_df.columns:
            source_df = source_df.withColumn("year", year(col("service_date")))
        if "month" not in source_df.columns:
            source_df = source_df.withColumn("month", month(col("service_date")))
        if "quarter" not in source_df.columns:
            source_df = source_df.withColumn("quarter", 
                concat(lit("Q"), ceil(col("month") / 3).cast("string")))
        
        # Write to partitioned Delta table
        source_df.write \
            .format("delta") \
            .mode("overwrite") \
            .partitionBy("practice_id", "year", "month") \
            .option("path", target_path) \
            .saveAsTable("medical_billing_optimized")
        
        logger.info("Migration completed successfully")
    
    def create_aggregation_tables(self):
        """Create pre-aggregated tables for common queries"""
        logger.info("Creating aggregation tables...")
        
        # Monthly practice summary
        monthly_summary = self.spark.sql("""
            CREATE OR REPLACE TABLE monthly_practice_summary
            USING DELTA
            LOCATION '/mnt/medical-billing/aggregations/monthly_practice/'
            AS SELECT 
                practice_id,
                year,
                month,
                location,
                specialty,
                COUNT(*) as claim_count,
                SUM(charge_amount) as total_charges,
                SUM(allowed_amount) as total_allowed,
                SUM(paid_amount) as total_payments,
                SUM(adjustment_amount) as total_adjustments,
                AVG(paid_amount) as avg_payment,
                COUNT(DISTINCT patient_id) as unique_patients,
                COUNT(DISTINCT provider_id) as active_providers
            FROM medical_billing_optimized
            WHERE claim_status = 'Paid'
            GROUP BY practice_id, year, month, location, specialty
        """)
        
        # Provider performance summary
        provider_summary = self.spark.sql("""
            CREATE OR REPLACE TABLE provider_performance_summary
            USING DELTA
            LOCATION '/mnt/medical-billing/aggregations/provider_performance/'
            AS SELECT 
                provider_id,
                practice_id,
                specialty,
                year,
                month,
                COUNT(*) as procedures_performed,
                SUM(paid_amount) as total_revenue,
                AVG(paid_amount) as avg_procedure_value,
                COUNT(DISTINCT patient_id) as patients_served,
                COUNT(DISTINCT procedure_code) as procedure_variety
            FROM medical_billing_optimized
            WHERE claim_status = 'Paid'
            GROUP BY provider_id, practice_id, specialty, year, month
        """)
        
        # Procedure code analysis
        procedure_summary = self.spark.sql("""
            CREATE OR REPLACE TABLE procedure_code_summary
            USING DELTA
            LOCATION '/mnt/medical-billing/aggregations/procedure_analysis/'
            AS SELECT 
                procedure_code,
                specialty,
                year,
                month,
                COUNT(*) as procedure_count,
                SUM(paid_amount) as total_revenue,
                AVG(paid_amount) as avg_reimbursement,
                STDDEV(paid_amount) as reimbursement_stddev,
                MIN(paid_amount) as min_reimbursement,
                MAX(paid_amount) as max_reimbursement
            FROM medical_billing_optimized
            WHERE claim_status = 'Paid'
            GROUP BY procedure_code, specialty, year, month
        """)
        
        logger.info("Aggregation tables created successfully")
    
    def optimize_tables(self):
        """Apply Z-ordering and optimization to all tables"""
        logger.info("Optimizing tables with Z-ordering...")
        
        # Optimize main billing table
        main_table = DeltaTable.forName(self.spark, "medical_billing_optimized")
        main_table.optimize().executeZOrderBy(
            "service_date", "provider_id", "procedure_code", "claim_status"
        )
        
        # Optimize aggregation tables
        for table_name in ["monthly_practice_summary", "provider_performance_summary", "procedure_code_summary"]:
            table = DeltaTable.forName(self.spark, table_name)
            if table_name == "monthly_practice_summary":
                table.optimize().executeZOrderBy("practice_id", "year", "month")
            elif table_name == "provider_performance_summary":
                table.optimize().executeZOrderBy("provider_id", "year", "month")
            else:  # procedure_code_summary
                table.optimize().executeZOrderBy("procedure_code", "specialty", "year")
        
        logger.info("Table optimization completed")
    
    def update_table_statistics(self):
        """Update table statistics for query optimization"""
        logger.info("Updating table statistics...")
        
        tables = [
            "medical_billing_optimized",
            "monthly_practice_summary", 
            "provider_performance_summary",
            "procedure_code_summary"
        ]
        
        for table in tables:
            self.spark.sql(f"ANALYZE TABLE {table} COMPUTE STATISTICS FOR ALL COLUMNS")
            logger.info(f"Statistics updated for {table}")
    
    def vacuum_old_files(self, retention_hours=168):  # 7 days
        """Clean up old files to reduce storage costs"""
        logger.info(f"Vacuuming old files (retention: {retention_hours} hours)...")
        
        tables = [
            "medical_billing_optimized",
            "monthly_practice_summary",
            "provider_performance_summary", 
            "procedure_code_summary"
        ]
        
        for table in tables:
            delta_table = DeltaTable.forName(self.spark, table)
            delta_table.vacuum(retention_hours)
            logger.info(f"Vacuumed {table}")
    
    def create_performance_monitoring_view(self):
        """Create view for monitoring query performance"""
        logger.info("Creating performance monitoring view...")
        
        self.spark.sql("""
            CREATE OR REPLACE VIEW query_performance_monitor AS
            SELECT 
                DATE(service_date) as query_date,
                practice_id,
                COUNT(*) as records_accessed,
                AVG(paid_amount) as avg_amount,
                COUNT(DISTINCT provider_id) as providers_involved,
                COUNT(DISTINCT procedure_code) as procedures_involved
            FROM medical_billing_optimized
            WHERE service_date >= current_date() - INTERVAL 30 DAYS
            GROUP BY DATE(service_date), practice_id
            ORDER BY query_date DESC, practice_id
        """)
    
    def run_full_optimization(self, source_table="medical_billing_raw"):
        """Run complete optimization process"""
        logger.info("Starting full optimization process...")
        
        try:
            # Step 1: Migrate to partitioned structure
            target_path = "/mnt/medical-billing/optimized/"
            self.migrate_to_partitioned_table(source_table, target_path)
            
            # Step 2: Create aggregation tables
            self.create_aggregation_tables()
            
            # Step 3: Optimize all tables
            self.optimize_tables()
            
            # Step 4: Update statistics
            self.update_table_statistics()
            
            # Step 5: Create monitoring views
            self.create_performance_monitoring_view()
            
            # Step 6: Clean up old files
            self.vacuum_old_files()
            
            logger.info("Full optimization process completed successfully!")
            
            # Generate performance report
            self.generate_optimization_report()
            
        except Exception as e:
            logger.error(f"Optimization failed: {str(e)}")
            raise
    
    def generate_optimization_report(self):
        """Generate optimization performance report"""
        logger.info("Generating optimization report...")
        
        # Table sizes
        table_stats = self.spark.sql("""
            SELECT 
                'medical_billing_optimized' as table_name,
                COUNT(*) as record_count,
                COUNT(DISTINCT practice_id) as unique_practices,
                COUNT(DISTINCT provider_id) as unique_providers,
                MIN(service_date) as earliest_date,
                MAX(service_date) as latest_date
            FROM medical_billing_optimized
            
            UNION ALL
            
            SELECT 
                'monthly_practice_summary' as table_name,
                COUNT(*) as record_count,
                COUNT(DISTINCT practice_id) as unique_practices,
                0 as unique_providers,
                NULL as earliest_date,
                NULL as latest_date
            FROM monthly_practice_summary
        """)
        
        table_stats.show()
        
        # Performance metrics
        performance_metrics = self.spark.sql("""
            SELECT 
                practice_id,
                COUNT(*) as total_claims,
                SUM(paid_amount) as total_revenue,
                AVG(paid_amount) as avg_claim_value,
                COUNT(DISTINCT procedure_code) as procedure_diversity
            FROM medical_billing_optimized
            WHERE service_date >= current_date() - INTERVAL 90 DAYS
            GROUP BY practice_id
            ORDER BY total_revenue DESC
        """)
        
        performance_metrics.show()
        
        logger.info("Optimization report generated successfully")

# Automated maintenance job
def run_weekly_maintenance():
    """Weekly maintenance job for ongoing optimization"""
    optimizer = MedicalBillingOptimizer()
    
    try:
        # Optimize tables
        optimizer.optimize_tables()
        
        # Update statistics
        optimizer.update_table_statistics()
        
        # Clean up old files
        optimizer.vacuum_old_files()
        
        # Generate report
        optimizer.generate_optimization_report()
        
        logger.info("Weekly maintenance completed successfully")
        
    except Exception as e:
        logger.error(f"Weekly maintenance failed: {str(e)}")
        # Send alert notification here
        raise

if __name__ == "__main__":
    # Initialize optimizer
    optimizer = MedicalBillingOptimizer()
    
    # Run full optimization
    optimizer.run_full_optimization()