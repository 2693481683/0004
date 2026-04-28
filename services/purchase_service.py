from datetime import datetime
from models import db, PurchaseRequest, ApprovalRecord, Venue, User, EquipmentCategory
from config import Config

class PurchaseService:
    @staticmethod
    def generate_request_number():
        today = datetime.now()
        prefix = f'PO{today.year}{today.month:02d}{today.day:02d}'
        count = PurchaseRequest.query.filter(
            PurchaseRequest.request_number.like(f'{prefix}%')
        ).count()
        return f'{prefix}{count + 1:04d}'
    
    @staticmethod
    def create_purchase_request(requester_id, venue_id, equipment_name, 
                                 category_id=None, specifications=None, quantity=1, 
                                 estimated_price=0, purpose=None):
        venue = Venue.query.get(venue_id)
        if not venue:
            return None, '场馆不存在'
        
        total_amount = estimated_price * quantity
        
        budget_warning = False
        if venue.used_budget + total_amount > venue.annual_budget:
            budget_warning = True
        elif venue.used_budget + total_amount > venue.annual_budget * Config.BUDGET_WARNING_THRESHOLD:
            budget_warning = True
        
        current_approval_level = 1
        if budget_warning:
            current_approval_level = 1
        
        request = PurchaseRequest(
            request_number=PurchaseService.generate_request_number(),
            requester_id=requester_id,
            venue_id=venue_id,
            category_id=category_id,
            equipment_name=equipment_name,
            specifications=specifications,
            quantity=quantity,
            estimated_price=estimated_price,
            total_amount=total_amount,
            purpose=purpose,
            status='pending',
            current_approval_level=current_approval_level,
            budget_warning=budget_warning
        )
        db.session.add(request)
        db.session.commit()
        
        return request, '采购申请创建成功'
    
    @staticmethod
    def get_purchase_request_by_id(request_id):
        return PurchaseRequest.query.get(request_id)
    
    @staticmethod
    def get_all_purchase_requests(status=None, venue_id=None, requester_id=None):
        query = PurchaseRequest.query
        
        if status:
            query = query.filter_by(status=status)
        if venue_id:
            query = query.filter_by(venue_id=venue_id)
        if requester_id:
            query = query.filter_by(requester_id=requester_id)
        
        return query.order_by(PurchaseRequest.created_at.desc()).all()
    
    @staticmethod
    def get_pending_approvals(user_id, user_role):
        level_mapping = {
            'manager': [1, 2],
            'admin': [3, 4]
        }
        levels = level_mapping.get(user_role, [])
        
        if not levels:
            return []
        
        return PurchaseRequest.query.filter(
            PurchaseRequest.status.in_(['pending', 'under_review']),
            PurchaseRequest.current_approval_level.in_(levels)
        ).all()
    
    @staticmethod
    def process_approval(request_id, approver_id, approval_level, action, comments=None):
        request = PurchaseRequest.query.get(request_id)
        if not request:
            return None, '采购申请不存在'
        
        if request.status not in ['pending', 'under_review']:
            return None, '采购申请已处理，无法继续审批'
        
        if action not in ApprovalRecord.ACTION_OPTIONS:
            return None, '无效的审批操作'
        
        approval_record = ApprovalRecord(
            request_id=request_id,
            approver_id=approver_id,
            approval_level=approval_level,
            action=action,
            comments=comments
        )
        db.session.add(approval_record)
        
        if action == 'approved':
            next_level = approval_level + 1
            
            max_level = 4 if request.budget_warning else 2
            
            if next_level > max_level:
                request.status = 'approved'
                request.approved_at = datetime.now()
                
                venue = Venue.query.get(request.venue_id)
                if venue:
                    venue.used_budget += request.total_amount
                
                message = '采购申请已完全审批通过'
            else:
                request.status = 'under_review'
                request.current_approval_level = next_level
                message = f'采购申请已通过第{approval_level}级审批，进入第{next_level}级审批'
        
        elif action == 'rejected':
            request.status = 'rejected'
            message = '采购申请已被拒绝'
        
        elif action == 'returned':
            request.status = 'pending'
            request.current_approval_level = 1
            message = '采购申请已退回，需要重新提交'
        
        db.session.commit()
        return request, message
    
    @staticmethod
    def cancel_purchase_request(request_id, user_id):
        request = PurchaseRequest.query.get(request_id)
        if not request:
            return None, '采购申请不存在'
        
        if request.requester_id != user_id:
            return None, '只有申请人可以取消申请'
        
        if request.status not in ['pending', 'under_review']:
            return None, '该申请已无法取消'
        
        request.status = 'cancelled'
        db.session.commit()
        return request, '采购申请已取消'
    
    @staticmethod
    def check_budget_availability(venue_id, estimated_amount):
        venue = Venue.query.get(venue_id)
        if not venue:
            return False, '场馆不存在', 0
        
        remaining = venue.annual_budget - venue.used_budget
        available = remaining >= estimated_amount
        
        warning = False
        if venue.used_budget + estimated_amount > venue.annual_budget * Config.BUDGET_WARNING_THRESHOLD:
            warning = True
        
        return available, f'剩余预算: {remaining}', warning
