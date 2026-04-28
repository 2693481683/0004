from datetime import datetime, timedelta
from models import db, MaintenancePlan, MaintenanceRecord, Equipment, EquipmentCategory, User

class MaintenanceService:
    @staticmethod
    def generate_plan_number():
        today = datetime.now()
        prefix = f'MP{today.year}{today.month:02d}'
        count = MaintenancePlan.query.filter(
            MaintenancePlan.plan_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def generate_record_number():
        today = datetime.now()
        prefix = f'MR{today.year}{today.month:02d}{today.day:02d}'
        count = MaintenanceRecord.query.filter(
            MaintenanceRecord.record_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def create_maintenance_plan(category_id, plan_name, cycle_days=30, 
                                 description=None, check_items=None):
        category = EquipmentCategory.query.get(category_id)
        if not category:
            return None, '器材类别不存在'
        
        plan = MaintenancePlan(
            plan_number=MaintenanceService.generate_plan_number(),
            category_id=category_id,
            plan_name=plan_name,
            cycle_days=cycle_days,
            description=description,
            check_items=check_items
        )
        db.session.add(plan)
        db.session.commit()
        return plan, '维保计划创建成功'
    
    @staticmethod
    def get_maintenance_plan_by_id(plan_id):
        return MaintenancePlan.query.get(plan_id)
    
    @staticmethod
    def get_all_maintenance_plans(is_active=None):
        query = MaintenancePlan.query
        if is_active is not None:
            query = query.filter_by(is_active=is_active)
        return query.all()
    
    @staticmethod
    def update_maintenance_plan(plan_id, **kwargs):
        plan = MaintenancePlan.query.get(plan_id)
        if not plan:
            return None, '维保计划不存在'
        
        for key, value in kwargs.items():
            if hasattr(plan, key):
                setattr(plan, key, value)
        
        db.session.commit()
        return plan, '维保计划更新成功'
    
    @staticmethod
    def get_equipment_due_for_maintenance():
        today = datetime.now()
        return Equipment.query.filter(
            Equipment.next_inspection_date <= today,
            Equipment.status != 'scrapped'
        ).all()
    
    @staticmethod
    def create_scheduled_maintenance(equipment_id, plan_id=None, operator_id=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if equipment.status == 'scrapped':
            return None, '器材已报废'
        
        plan = None
        if plan_id:
            plan = MaintenancePlan.query.get(plan_id)
        elif equipment.category:
            plan = MaintenancePlan.query.filter_by(
                category_id=equipment.category_id,
                is_active=True
            ).first()
        
        next_maintenance_date = None
        if plan:
            next_maintenance_date = datetime.now() + timedelta(days=plan.cycle_days)
        elif equipment.category:
            next_maintenance_date = datetime.now() + timedelta(days=equipment.category.inspection_cycle_days)
        
        record = MaintenanceRecord(
            record_number=MaintenanceService.generate_record_number(),
            equipment_id=equipment_id,
            plan_id=plan.id if plan else None,
            operator_id=operator_id,
            status='scheduled',
            next_maintenance_date=next_maintenance_date
        )
        db.session.add(record)
        db.session.commit()
        
        return record, '维保任务创建成功'
    
    @staticmethod
    def get_maintenance_record_by_id(record_id):
        return MaintenanceRecord.query.get(record_id)
    
    @staticmethod
    def get_all_maintenance_records(status=None, equipment_id=None, operator_id=None):
        query = MaintenanceRecord.query
        
        if status:
            query = query.filter_by(status=status)
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        if operator_id:
            query = query.filter_by(operator_id=operator_id)
        
        return query.order_by(MaintenanceRecord.created_at.desc()).all()
    
    @staticmethod
    def start_maintenance(record_id, operator_id):
        record = MaintenanceRecord.query.get(record_id)
        if not record:
            return None, '维保记录不存在'
        
        if record.status not in ['scheduled', 'in_progress']:
            return None, '该维保任务无法开始'
        
        record.status = 'in_progress'
        record.operator_id = operator_id
        record.maintenance_date = datetime.now()
        
        db.session.commit()
        return record, '维保任务已开始'
    
    @staticmethod
    def complete_maintenance(record_id, check_results=None, issues_found=None, 
                              solutions=None, next_maintenance_date=None):
        record = MaintenanceRecord.query.get(record_id)
        if not record:
            return None, '维保记录不存在'
        
        if record.status != 'in_progress':
            return None, '该维保任务不在进行中'
        
        record.status = 'completed'
        record.check_results = check_results
        record.issues_found = issues_found
        record.solutions = solutions
        
        equipment = Equipment.query.get(record.equipment_id)
        if equipment:
            equipment.last_inspection_date = datetime.now()
            
            if next_maintenance_date:
                equipment.next_inspection_date = next_maintenance_date
                record.next_maintenance_date = next_maintenance_date
            elif record.plan:
                next_date = datetime.now() + timedelta(days=record.plan.cycle_days)
                equipment.next_inspection_date = next_date
                record.next_maintenance_date = next_date
        
        db.session.commit()
        return record, '维保任务已完成'
    
    @staticmethod
    def get_equipment_maintenance_history(equipment_id):
        return MaintenanceRecord.query.filter_by(
            equipment_id=equipment_id
        ).order_by(MaintenanceRecord.maintenance_date.desc()).all()
    
    @staticmethod
    def generate_monthly_maintenance_report(year, month):
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)
        
        records = MaintenanceRecord.query.filter(
            MaintenanceRecord.maintenance_date >= start_date,
            MaintenanceRecord.maintenance_date < end_date,
            MaintenanceRecord.status == 'completed'
        ).all()
        
        report = {
            'period': f'{year}年{month}月',
            'total_maintenance': len(records),
            'equipment_count': len(set(r.equipment_id for r in records)),
            'issues_found': sum(1 for r in records if r.issues_found),
            'by_category': {},
            'details': []
        }
        
        for record in records:
            equipment = record.equipment
            if equipment and equipment.category:
                category_name = equipment.category.name
                if category_name not in report['by_category']:
                    report['by_category'][category_name] = 0
                report['by_category'][category_name] += 1
            
            report['details'].append({
                'equipment_name': equipment.name if equipment else '未知',
                'maintenance_date': record.maintenance_date,
                'operator': record.operator.name if record.operator else '未知',
                'issues_found': record.issues_found,
                'solutions': record.solutions
            })
        
        return report, '维保报告生成成功'
