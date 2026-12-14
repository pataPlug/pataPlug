# PHealth persistence mapping. Service-specific relational entities can be added here.
from sqlalchemy import Table,Column,String,MetaData
metadata=MetaData()
phealth_records=Table("service_records",metadata,Column("id",String,primary_key=True),Column("service_key",String),Column("title",String),Column("description",String),Column("status",String))
