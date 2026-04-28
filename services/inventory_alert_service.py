from datetime import datetime, timedelta
from models import db, InventoryAlert, Equipment, EquipmentCategory, Venue, PurchaseRequest
from config import Config

class InventoryAlertService:
    @staticmethod
    def generate_alert_number():
        today = datetime.now()
        prefix = f'IA{today.year}{today.month:02d}{today.day:02d}'
        count = InventoryAlert.query.filter(
            InventoryAlert.alert_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def check_low_stock_alerts():
        alerts_created = []
        
        consumable_categories = EquipmentCategory.query.filter_by(
            is_consumable=True
        ).all()
        
        for category in consumable_categories:
            equipment_list = Equipment.query.filter_by(
                category_id=category.id
            ).all()
            
            for equipment in equipment_list:
                if equipment.stock_quantity <= equipment.min_stock_quantity:
                    existing_alert = InventoryAlert.query.filter_by(
                        equipment_id=equipment.id,
                        alert_type='low_stock',
                        status='active'
                    ).first()
                    
                    if not existing_alert:
                        alert = InventoryAlert(
                            alert_number=InventoryAlertService.generate_alert_number(),
                            equipment_id=equipment.id,
                            venue_id=equipment.venue_id,
                            alert_type='low_stock',
                            current_quantity=equipment.stock_quantity,
                            min_quantity=equipment.min_stock_quantity,
                            threshold=category.inventory_warning_threshold,
                            status='active'
                        )
                        db.session.add(alert)
                        alerts_created.append(alert)
        
        if alerts_created:
            db.session.commit()
        
        return alerts_created
    
    @staticmethod
    def check_expiring_alerts():
        alerts_created = []
        today = datetime.now()
        
        equipment_list = Equipment.query.filter(
            Equipment.status != 'scrapped',
            Equipment.purchase_date != None
        ).all()
        
        for equipment in equipment_list:
            if not equipment.category:
                continue
            
            lifespan_months = equipment.category.lifespan_months
            if lifespan_months <= 0:
                continue
            
            expiry_date = equipment.purchase_date + timedelta(days=lifespan_months * 30)
            warning_date = expiry_date - timedelta(days=90)
            
            if today >= warning_date and today < expiry_date:
                existing_alert = InventoryAlert.query.filter_by(
                    equipment_id=equipment.id,
                    alert_type='expiring',
                    status='active'
                ).first()
                
                if not existing_alert:
                    alert = InventoryAlert(
                        alert_number=InventoryAlertService.generate_alert_number(),
                        equipment_id=equipment.id,
                        venue_id=equipment.venue_id,
                        alert_type='expiring',
                        current_quantity=1,
                        min_quantity=0,
                        threshold=90,
                        status='active'
                    )
                    db.session.add(alert)
                    alerts_created.append(alert)
        
        if alerts_created:
            db.session.commit()
        
        return alerts_created
    
    @staticmethod
    def check_all_alerts():
        low_stock_alerts = InventoryAlertService.check_low_stock_alerts()
        expiring_alerts = InventoryAlertService.check_expiring_alerts()
        
        return {
            'low_stock': low_stock_alerts,
            'expiring': expiring_alerts
        }
    
    @staticmethod
    def get_alert_by_id(alert_id):
        return InventoryAlert.query.get(alert_id)
    
    @staticmethod
    def get_active_alerts(alert_type=None, venue_id=None):
        query = InventoryAlert.query.filter_by(status='active')
        
        if alert_type:
            query = query.filter_by(alert_type=alert_type)
        if venue_id:
            query = query.filter_by(venue_id=venue_id)
        
        return query.order_by(InventoryAlert.created_at.desc()).all()
    
    @staticmethod
    def get_alerts_by_equipment(equipment_id):
        return InventoryAlert.query.filter_by(
            equipment_id=equipment_id
        ).order_by(InventoryAlert.created_at.desc()).all()
    
    @staticmethod
    def resolve_alert(alert_id, resolved_by, resolution_notes=None):
        alert = InventoryAlert.query.get(alert_id)
        if not alert:
            return None, '预警记录不存在'
        
        if alert.status != 'active':
            return None, '该预警已处理'
        
        alert.status = 'resolved'
        alert.resolved_at = datetime.now()
        alert.resolved_by = resolved_by
        alert.resolution_notes = resolution_notes
        
        db.session.commit()
        return alert, '预警已处理'
    
    @staticmethod
    def dismiss_alert(alert_id, resolved_by):
        alert = InventoryAlert.query.get(alert_id)
        if not alert:
            return None, '预警记录不存在'
        
        if alert.status != 'active':
            return None, '该预警已处理'
        
        alert.status = 'dismissed'
        alert.resolved_at = datetime.now()
        alert.resolved_by = resolved_by
        
        db.session.commit()
        return alert, '预警已忽略'
    
    @staticmethod
    def create_purchase_suggestion(alert_id):
        alert = InventoryAlert.query.get(alert_id)
        if not alert:
            return None, '预警记录不存在'
        
        if alert.alert_type != 'low_stock':
            return None, '只有库存预警可以生成采购建议'
        
        equipment = Equipment.query.get(alert.equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        suggested_quantity = equipment.min_stock_quantity * 2
        
        suggestion = {
            'equipment_name': equipment.name,
            'equipment_id': equipment.id,
            'current_quantity': alert.current_quantity,
            'min_quantity': alert.min_quantity,
            'suggested_quantity': suggested_quantity,
            'category': equipment.category.name if equipment.category else '未知',
            'venue': equipment.venue.name if equipment.venue else '未知'
        }
        
        return suggestion, '采购建议生成成功'
    
    @staticmethod
    def auto_generate_purchase_request(alert_id, requester_id):
        alert = InventoryAlert.query.get(alert_id)
        if not alert:
            return None, '预警记录不存在'
        
        equipment = Equipment.query.get(alert.equipment_id)
        if not equipment:
            return None, '器材不存在'
        
        from services.purchase_service import PurchaseService
        
        suggested_quantity = equipment.min_stock_quantity * 2
        
        request, message = PurchaseService.create_purchase_request(
            requester_id=requester_id,
            venue_id=equipment.venue_id,
            equipment_name=equipment.name,
            category_id=equipment.category_id,
            specifications=equipment.specifications,
            quantity=suggested_quantity,
            estimated_price=equipment.purchase_price,
            purpose=f'库存补充 - 由库存预警自动生成（当前库存: {alert.current_quantity}）'
        )
        
        if request:
            InventoryAlertService.resolve_alert(
                alert_id, requester_id,
                f'已自动生成采购申请: {request.request_number}'
            )
        
        return request, message
