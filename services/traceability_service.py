from datetime import datetime
from models import db, Equipment, ScanHistory, BorrowRecord, RepairRecord, MaintenanceRecord

class TraceabilityService:
    @staticmethod
    def generate_qrcode(equipment_id):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        qrcode = equipment.generate_qrcode()
        db.session.commit()
        
        return qrcode, '二维码生成成功'
    
    @staticmethod
    def generate_barcode(equipment_id):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        barcode = equipment.generate_barcode()
        db.session.commit()
        
        return barcode, '条码生成成功'
    
    @staticmethod
    def get_equipment_by_qrcode(qrcode):
        return Equipment.query.filter_by(qrcode=qrcode).first()
    
    @staticmethod
    def get_equipment_by_barcode(barcode):
        return Equipment.query.filter_by(barcode=barcode).first()
    
    @staticmethod
    def get_equipment_by_serial(serial_number):
        return Equipment.query.filter_by(serial_number=serial_number).first()
    
    @staticmethod
    def scan_equipment(equipment_id, user_id, scan_type, location=None, remarks=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        if scan_type not in ScanHistory.SCAN_TYPES:
            return None, '无效的扫描类型'
        
        scan_result = f'{equipment.name} - {equipment.status}'
        
        scan_history = ScanHistory(
            equipment_id=equipment_id,
            user_id=user_id,
            scan_type=scan_type,
            scan_result=scan_result,
            scan_time=datetime.now(),
            location=location,
            remarks=remarks
        )
        db.session.add(scan_history)
        db.session.commit()
        
        return scan_history, '扫描记录已保存'
    
    @staticmethod
    def get_equipment_traceability(equipment_id):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        traceability = {
            'equipment': {
                'id': equipment.id,
                'name': equipment.name,
                'serial_number': equipment.serial_number,
                'qrcode': equipment.qrcode,
                'barcode': equipment.barcode,
                'model': equipment.model,
                'status': equipment.status,
                'status_name': Equipment.STATUS_NAMES.get(equipment.status, equipment.status),
                'purchase_date': equipment.purchase_date,
                'purchase_price': equipment.purchase_price,
                'current_value': equipment.current_value,
                'use_count': equipment.use_count,
                'maintenance_count': equipment.maintenance_count,
                'venue': equipment.venue.name if equipment.venue else '未分配',
                'location_detail': equipment.location_detail
            },
            'borrow_history': [],
            'repair_history': [],
            'maintenance_history': [],
            'scan_history': []
        }
        
        borrow_records = BorrowRecord.query.filter_by(
            equipment_id=equipment_id
        ).order_by(BorrowRecord.borrow_date.desc()).limit(20).all()
        
        for record in borrow_records:
            traceability['borrow_history'].append({
                'id': record.id,
                'borrow_number': record.borrow_number,
                'borrower': record.borrower.name if record.borrower else '未知',
                'borrow_date': record.borrow_date,
                'expected_return_date': record.expected_return_date,
                'actual_return_date': record.actual_return_date,
                'status': record.status,
                'purpose': record.purpose
            })
        
        repair_records = RepairRecord.query.filter_by(
            equipment_id=equipment_id
        ).order_by(RepairRecord.report_date.desc()).limit(10).all()
        
        for record in repair_records:
            traceability['repair_history'].append({
                'id': record.id,
                'repair_number': record.repair_number,
                'reporter': record.reporter.name if record.reporter else '未知',
                'report_date': record.report_date,
                'damage_description': record.damage_description,
                'repair_cost': record.repair_cost,
                'status': record.status,
                'repaired_by': record.repaired_by
            })
        
        maintenance_records = MaintenanceRecord.query.filter_by(
            equipment_id=equipment_id
        ).order_by(MaintenanceRecord.maintenance_date.desc()).limit(10).all()
        
        for record in maintenance_records:
            traceability['maintenance_history'].append({
                'id': record.id,
                'record_number': record.record_number,
                'operator': record.operator.name if record.operator else '未知',
                'maintenance_date': record.maintenance_date,
                'check_results': record.check_results,
                'issues_found': record.issues_found,
                'solutions': record.solutions,
                'status': record.status
            })
        
        scan_history = ScanHistory.query.filter_by(
            equipment_id=equipment_id
        ).order_by(ScanHistory.scan_time.desc()).limit(20).all()
        
        for scan in scan_history:
            traceability['scan_history'].append({
                'id': scan.id,
                'scan_type': scan.scan_type,
                'scan_result': scan.scan_result,
                'scan_time': scan.scan_time,
                'user': scan.user.name if scan.user else '未知',
                'location': scan.location
            })
        
        return traceability, '溯源信息获取成功'
    
    @staticmethod
    def get_scan_history(equipment_id=None, user_id=None, scan_type=None, limit=50):
        query = ScanHistory.query
        
        if equipment_id:
            query = query.filter_by(equipment_id=equipment_id)
        if user_id:
            query = query.filter_by(user_id=user_id)
        if scan_type:
            query = query.filter_by(scan_type=scan_type)
        
        return query.order_by(ScanHistory.scan_time.desc()).limit(limit).all()
    
    @staticmethod
    def verify_equipment(equipment_id, user_id, location=None):
        equipment = Equipment.query.get(equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        scan_history, message = TraceabilityService.scan_equipment(
            equipment_id, user_id, 'verify', location,
            f'器材验证: 状态={equipment.status}'
        )
        
        verify_result = {
            'equipment': {
                'id': equipment.id,
                'name': equipment.name,
                'serial_number': equipment.serial_number,
                'qrcode': equipment.qrcode,
                'barcode': equipment.barcode,
                'status': equipment.status,
                'status_name': Equipment.STATUS_NAMES.get(equipment.status, equipment.status),
                'venue': equipment.venue.name if equipment.venue else '未分配',
                'location_detail': equipment.location_detail
            },
            'scan_time': scan_history.scan_time if scan_history else datetime.now()
        }
        
        return verify_result, '器材验证成功'
