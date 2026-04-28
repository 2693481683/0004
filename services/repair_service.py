from datetime import datetime
from models import db, RepairRecord, ScrappedRecord, Equipment, User, Venue

class RepairService:
    @staticmethod
    def generate_repair_number():
        today = datetime.now()
        prefix = f'RR{today.year}{today.month:02d}{today.day:02d}'
        count = RepairRecord.query.filter(
            RepairRecord.repair_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def create_repair_request(equipment_id, reporter_id, damage_description):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if equipment.status == 'under_repair':
            return None, '该器材已在维修中'
        
        if equipment.status == 'scrapped':
            return None, '该器材已报废'
        
        repair_record = RepairRecord(
            repair_number=RepairService.generate_repair_number(),
            equipment_id=equipment_id,
            reporter_id=reporter_id,
            damage_description=damage_description,
            status='pending'
        )
        
        equipment.status = 'under_repair'
        
        db.session.add(repair_record)
        db.session.commit()
        
        return repair_record, '报修申请创建成功'
    
    @staticmethod
    def get_repair_record_by_id(record_id):
        return RepairRecord.query.get(record_id)
    
    @staticmethod
    def get_all_repair_records(status=None, equipment_id=None, reporter_id=None):
        query = RepairRecord.query
        
        if status:
            query = query.filter_by(status=status)
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        if reporter_id:
            query = query.filter_by(reporter_id=reporter_id)
        
        return query.order_by(RepairRecord.created_at.desc()).all()
    
    @staticmethod
    def start_repair(record_id, repair_description=None, repaired_by=None):
        record = RepairRecord.query.get(record_id)
        if not record:
            return None, '维修记录不存在'
        
        if record.status != 'pending':
            return None, '该维修记录已处理'
        
        record.status = 'under_repair'
        record.repair_start_date = datetime.now()
        if repair_description:
            record.repair_description = repair_description
        if repaired_by:
            record.repaired_by = repaired_by
        
        db.session.commit()
        return record, '维修已开始'
    
    @staticmethod
    def complete_repair(record_id, repair_cost=0, repair_description=None):
        record = RepairRecord.query.get(record_id)
        if not record:
            return None, '维修记录不存在'
        
        if record.status != 'under_repair':
            return None, '该维修记录不在维修中'
        
        record.status = 'repaired'
        record.repair_end_date = datetime.now()
        record.repair_cost = repair_cost
        if repair_description:
            record.repair_description = repair_description
        
        equipment = Equipment.query.get(record.equipment_id)
        if equipment:
            equipment.status = 'available'
            equipment.maintenance_count += 1
        
        db.session.commit()
        return record, '维修已完成'
    
    @staticmethod
    def scrap_from_repair(record_id, reason=None):
        record = RepairRecord.query.get(record_id)
        if not record:
            return None, '维修记录不存在'
        
        if record.status == 'repaired':
            return None, '该器材已维修完成，无需报废'
        
        equipment = Equipment.query.get(record.equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        scrapped_record = ScrappedRecord(
            scrapped_number=ScrapService.generate_scrapped_number(),
            equipment_id=equipment.id,
            applicant_id=record.reporter_id,
            venue_id=equipment.venue_id,
            reason=reason or f'维修无法修复: {record.damage_description}',
            status='pending'
        )
        
        record.status = 'scrapped'
        equipment.status = 'scrapped'
        
        db.session.add(scrapped_record)
        db.session.commit()
        
        return scrapped_record, '器材已标记为报废'


class ScrapService:
    @staticmethod
    def generate_scrapped_number():
        today = datetime.now()
        prefix = f'SR{today.year}{today.month:02d}{today.day:02d}'
        count = ScrappedRecord.query.filter(
            ScrappedRecord.scrapped_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def create_scrap_request(equipment_id, applicant_id, reason, scrap_value=0):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if equipment.status == 'scrapped':
            return None, '该器材已报废'
        
        scrapped_record = ScrappedRecord(
            scrapped_number=ScrapService.generate_scrapped_number(),
            equipment_id=equipment_id,
            applicant_id=applicant_id,
            venue_id=equipment.venue_id,
            reason=reason,
            scrap_value=scrap_value,
            status='pending'
        )
        
        equipment.status = 'scrapped'
        
        db.session.add(scrapped_record)
        db.session.commit()
        
        return scrapped_record, '报废申请创建成功'
    
    @staticmethod
    def get_scrapped_record_by_id(record_id):
        return ScrappedRecord.query.get(record_id)
    
    @staticmethod
    def get_all_scrapped_records(status=None, equipment_id=None):
        query = ScrappedRecord.query
        
        if status:
            query = query.filter_by(status=status)
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        
        return query.order_by(ScrappedRecord.created_at.desc()).all()
    
    @staticmethod
    def approve_scrap(record_id, approver_id):
        record = ScrappedRecord.query.get(record_id)
        if not record:
            return None, '报废记录不存在'
        
        if record.status != 'pending':
            return None, '该报废申请已处理'
        
        record.status = 'approved'
        record.approved_at = datetime.now()
        record.approver_id = approver_id
        record.scrapped_date = datetime.now()
        
        equipment = Equipment.query.get(record.equipment_id)
        if equipment:
            equipment.status = 'scrapped'
        
        db.session.commit()
        return record, '报废申请已批准'
    
    @staticmethod
    def reject_scrap(record_id, approver_id, reason=None):
        record = ScrappedRecord.query.get(record_id)
        if not record:
            return None, '报废记录不存在'
        
        if record.status != 'pending':
            return None, '该报废申请已处理'
        
        record.status = 'rejected'
        record.approver_id = approver_id
        if reason:
            record.remarks = reason
        
        equipment = Equipment.query.get(record.equipment_id)
        if equipment:
            equipment.status = 'available'
        
        db.session.commit()
        return record, '报废申请已拒绝'
