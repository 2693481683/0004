from datetime import datetime
from models import db, InventoryCheck, InventoryDetail, Equipment, Venue, User

class InventoryService:
    @staticmethod
    def generate_check_number():
        today = datetime.now()
        prefix = f'IC{today.year}{today.month:02d}{today.day:02d}'
        count = InventoryCheck.query.filter(
            InventoryCheck.check_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def create_inventory_check(venue_id, checker_id):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        checker = User.query.get(checker_id)
        if not checker:
            return None, '盘点人不存在'
        
        equipment_list = Equipment.query.filter_by(venue_id=venue_id).filter(
            Equipment.status != 'scrapped'
        ).all()
        
        check = InventoryCheck(
            check_number=InventoryService.generate_check_number(),
            venue_id=venue_id,
            checker_id=checker_id,
            status='in_progress',
            total_equipment=len(equipment_list),
            checked_count=0,
            matched_count=0,
            mismatch_count=0
        )
        db.session.add(check)
        db.session.flush()
        
        for equipment in equipment_list:
            detail = InventoryDetail(
                check_id=check.id,
                equipment_id=equipment.id,
                expected_status=equipment.status,
                expected_location=equipment.location_detail or venue.name,
                is_matched=False
            )
            db.session.add(detail)
        
        db.session.commit()
        return check, '盘点任务创建成功'
    
    @staticmethod
    def get_inventory_check_by_id(check_id):
        return InventoryCheck.query.get(check_id)
    
    @staticmethod
    def get_all_inventory_checks(status=None, venue_id=None, checker_id=None):
        query = InventoryCheck.query
        
        if status:
            query = query.filter_by(status=status)
        if venue_id:
            query = query.filter_by(venue_id=venue_id)
        if checker_id:
            query = query.filter_by(checker_id=checker_id)
        
        return query.order_by(InventoryCheck.created_at.desc()).all()
    
    @staticmethod
    def get_pending_checks(checker_id):
        return InventoryCheck.query.filter_by(
            checker_id=checker_id,
            status='in_progress'
        ).all()
    
    @staticmethod
    def check_equipment(detail_id, actual_status, actual_location, mismatch_reason=None):
        detail = InventoryDetail.query.get(detail_id)
        if not detail:
            return None, '盘点明细不存在'
        
        check = InventoryCheck.query.get(detail.check_id)
        if not check or check.status != 'in_progress':
            return None, '该盘点任务已结束'
        
        detail.actual_status = actual_status
        detail.actual_location = actual_location
        
        is_matched = (
            detail.expected_status == actual_status and
            (detail.expected_location == actual_location or not actual_location)
        )
        detail.is_matched = is_matched
        
        if not is_matched and mismatch_reason:
            detail.mismatch_reason = mismatch_reason
            detail.correction_suggestion = InventoryService._generate_correction_suggestion(
                detail.expected_status, actual_status,
                detail.expected_location, actual_location,
                mismatch_reason
            )
        
        check.checked_count += 1
        if is_matched:
            check.matched_count += 1
        else:
            check.mismatch_count += 1
        
        db.session.commit()
        return detail, '器材盘点完成'
    
    @staticmethod
    def _generate_correction_suggestion(expected_status, actual_status, 
                                         expected_location, actual_location, reason):
        suggestions = []
        
        if expected_status != actual_status:
            if actual_status == 'lost':
                suggestions.append('建议：立即启动器材丢失追查流程，确认责任人')
            elif actual_status == 'under_repair':
                suggestions.append('建议：核实维修记录，更新系统状态')
            elif actual_status == 'in_use':
                suggestions.append('建议：核实借用记录，确认是否已归还')
        
        if expected_location != actual_location and actual_location:
            suggestions.append(f'建议：将器材从"{actual_location}"移回"{expected_location}"')
        
        if reason and '损坏' in reason:
            suggestions.append('建议：启动报修流程，安排维修')
        
        return '\n'.join(suggestions) if suggestions else '建议：进一步核实器材状态'
    
    @staticmethod
    def complete_inventory_check(check_id):
        check = InventoryCheck.query.get(check_id)
        if not check:
            return None, '盘点任务不存在'
        
        if check.status != 'in_progress':
            return None, '该盘点任务已结束'
        
        if check.checked_count < check.total_equipment:
            return None, f'还有 {check.total_equipment - check.checked_count} 件器材未盘点'
        
        check.status = 'completed'
        
        mismatch_details = InventoryDetail.query.filter_by(
            check_id=check_id,
            is_matched=False
        ).all()
        
        for detail in mismatch_details:
            equipment = Equipment.query.get(detail.equipment_id)
            if equipment and detail.actual_status:
                equipment.status = detail.actual_status
                if detail.actual_location:
                    equipment.location_detail = detail.actual_location
        
        db.session.commit()
        return check, '盘点任务完成'
    
    @staticmethod
    def generate_difference_report(check_id):
        check = InventoryCheck.query.get(check_id)
        if not check:
            return None, '盘点任务不存在'
        
        mismatch_details = InventoryDetail.query.filter_by(
            check_id=check_id,
            is_matched=False
        ).all()
        
        report = {
            'check_number': check.check_number,
            'venue_name': check.venue.name if check.venue else '未知',
            'check_date': check.check_date,
            'checker_name': check.checker.name if check.checker else '未知',
            'summary': {
                'total': check.total_equipment,
                'checked': check.checked_count,
                'matched': check.matched_count,
                'mismatched': check.mismatch_count
            },
            'differences': []
        }
        
        for detail in mismatch_details:
            equipment = detail.equipment
            report['differences'].append({
                'equipment_id': equipment.id,
                'equipment_name': equipment.name,
                'serial_number': equipment.serial_number,
                'expected_status': detail.expected_status,
                'actual_status': detail.actual_status,
                'expected_location': detail.expected_location,
                'actual_location': detail.actual_location,
                'mismatch_reason': detail.mismatch_reason,
                'correction_suggestion': detail.correction_suggestion
            })
        
        return report, '差异报告生成成功'
