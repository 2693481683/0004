from datetime import datetime, timedelta
from models import db, Equipment, BorrowRecord, RepairRecord, MaintenanceRecord, Venue, UsageStatistics
from sqlalchemy import func, desc

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

class ReportService:
    @staticmethod
    def get_borrow_statistics(start_date=None, end_date=None, venue_id=None):
        query = db.session.query(
            BorrowRecord.equipment_id,
            func.count(BorrowRecord.id).label('borrow_count'),
            func.count(func.distinct(BorrowRecord.borrower_id)).label('borrower_count')
        )
        
        if start_date:
            query = query.filter(BorrowRecord.borrow_date >= start_date)
        if end_date:
            query = query.filter(BorrowRecord.borrow_date <= end_date)
        if venue_id:
            query = query.filter(BorrowRecord.venue_id == venue_id)
        
        query = query.group_by(BorrowRecord.equipment_id).order_by(desc('borrow_count'))
        
        results = query.all()
        
        statistics = []
        for result in results:
            equipment = Equipment.query.get(result.equipment_id)
            if equipment:
                statistics.append({
                    'equipment_id': equipment.id,
                    'equipment_name': equipment.name,
                    'category': equipment.category.name if equipment.category else '未知',
                    'venue': equipment.venue.name if equipment.venue else '未知',
                    'borrow_count': result.borrow_count,
                    'borrower_count': result.borrower_count
                })
        
        return statistics
    
    @staticmethod
    def get_repair_statistics(start_date=None, end_date=None, venue_id=None):
        query = db.session.query(
            RepairRecord.equipment_id,
            func.count(RepairRecord.id).label('repair_count'),
            func.sum(RepairRecord.repair_cost).label('total_cost')
        )
        
        if start_date:
            query = query.filter(RepairRecord.report_date >= start_date)
        if end_date:
            query = query.filter(RepairRecord.report_date <= end_date)
        if venue_id:
            query = query.filter(
                RepairRecord.equipment.has(venue_id=venue_id)
            )
        
        query = query.group_by(RepairRecord.equipment_id).order_by(desc('repair_count'))
        
        results = query.all()
        
        statistics = []
        for result in results:
            equipment = Equipment.query.get(result.equipment_id)
            if equipment:
                statistics.append({
                    'equipment_id': equipment.id,
                    'equipment_name': equipment.name,
                    'category': equipment.category.name if equipment.category else '未知',
                    'venue': equipment.venue.name if equipment.venue else '未知',
                    'repair_count': result.repair_count,
                    'total_cost': result.total_cost or 0
                })
        
        return statistics
    
    @staticmethod
    def get_consumable_statistics(start_date=None, end_date=None, venue_id=None):
        from models import EquipmentCategory
        
        consumable_categories = EquipmentCategory.query.filter_by(
            is_consumable=True
        ).all()
        
        category_ids = [cat.id for cat in consumable_categories]
        
        query = db.session.query(
            Equipment.id,
            Equipment.name,
            Equipment.category_id,
            Equipment.stock_quantity,
            Equipment.min_stock_quantity,
            Equipment.use_count,
            Equipment.purchase_price
        ).filter(Equipment.category_id.in_(category_ids))
        
        if venue_id:
            query = query.filter(Equipment.venue_id == venue_id)
        
        results = query.all()
        
        statistics = []
        for result in results:
            category = EquipmentCategory.query.get(result.category_id)
            equipment = Equipment.query.get(result.id)
            
            statistics.append({
                'equipment_id': result.id,
                'equipment_name': result.name,
                'category': category.name if category else '未知',
                'venue': equipment.venue.name if equipment and equipment.venue else '未知',
                'stock_quantity': result.stock_quantity,
                'min_stock_quantity': result.min_stock_quantity,
                'use_count': result.use_count,
                'purchase_price': result.purchase_price,
                'is_low_stock': result.stock_quantity <= result.min_stock_quantity
            })
        
        return statistics
    
    @staticmethod
    def get_venue_usage_ranking(start_date=None, end_date=None):
        venues = Venue.query.all()
        
        ranking = []
        for venue in venues:
            borrow_count = db.session.query(func.count(BorrowRecord.id)).filter(
                BorrowRecord.venue_id == venue.id
            )
            if start_date:
                borrow_count = borrow_count.filter(BorrowRecord.borrow_date >= start_date)
            if end_date:
                borrow_count = borrow_count.filter(BorrowRecord.borrow_date <= end_date)
            
            borrow_count = borrow_count.scalar() or 0
            
            equipment_count = Equipment.query.filter_by(venue_id=venue.id).count()
            
            ranking.append({
                'venue_id': venue.id,
                'venue_name': venue.name,
                'borrow_count': borrow_count,
                'equipment_count': equipment_count,
                'usage_rate': borrow_count / max(equipment_count * 10, 1) if equipment_count > 0 else 0
            })
        
        ranking.sort(key=lambda x: x['borrow_count'], reverse=True)
        
        return ranking
    
    @staticmethod
    def get_equipment_allocation_suggestions():
        from models import AllocationSuggestion
        
        venues = Venue.query.all()
        if len(venues) < 2:
            return []
        
        suggestions = []
        
        for equipment in Equipment.query.filter(
            Equipment.status != 'scrapped'
        ).all():
            if not equipment.venue_id:
                continue
            
            usage_rate = equipment.use_count / max(equipment.maintenance_count + 1, 1)
            
            for venue in venues:
                if venue.id == equipment.venue_id:
                    continue
                
                same_category_equipment = Equipment.query.filter_by(
                    category_id=equipment.category_id,
                    venue_id=venue.id,
                    status='available'
                ).count()
                
                if same_category_equipment < 2 and usage_rate < 0.3:
                    suggestion = {
                        'equipment_id': equipment.id,
                        'equipment_name': equipment.name,
                        'from_venue_id': equipment.venue_id,
                        'from_venue_name': equipment.venue.name if equipment.venue else '未知',
                        'to_venue_id': venue.id,
                        'to_venue_name': venue.name,
                        'reason': f'该器材使用率较低 ({usage_rate:.1%})，而{venue.name}同类器材数量不足',
                        'from_venue_usage_rate': usage_rate,
                        'to_venue_equipment_count': same_category_equipment
                    }
                    suggestions.append(suggestion)
        
        return suggestions[:20]
    
    @staticmethod
    def update_usage_statistics(period_type='monthly'):
        from models import UsageStatistics
        
        today = datetime.now()
        
        if period_type == 'daily':
            start_date = datetime(today.year, today.month, today.day)
            end_date = start_date + timedelta(days=1)
        elif period_type == 'weekly':
            start_date = today - timedelta(days=today.weekday())
            end_date = start_date + timedelta(weeks=1)
        elif period_type == 'monthly':
            start_date = datetime(today.year, today.month, 1)
            if today.month == 12:
                end_date = datetime(today.year + 1, 1, 1)
            else:
                end_date = datetime(today.year, today.month + 1, 1)
        elif period_type == 'yearly':
            start_date = datetime(today.year, 1, 1)
            end_date = datetime(today.year + 1, 1, 1)
        else:
            return []
        
        existing = UsageStatistics.query.filter_by(
            period_type=period_type,
            period_start=start_date
        ).first()
        
        if existing:
            return []
        
        for equipment in Equipment.query.all():
            borrow_count = BorrowRecord.query.filter(
                BorrowRecord.equipment_id == equipment.id,
                BorrowRecord.borrow_date >= start_date,
                BorrowRecord.borrow_date < end_date
            ).count()
            
            maintenance_count = MaintenanceRecord.query.filter(
                MaintenanceRecord.equipment_id == equipment.id,
                MaintenanceRecord.maintenance_date >= start_date,
                MaintenanceRecord.maintenance_date < end_date
            ).count()
            
            repair_count = RepairRecord.query.filter(
                RepairRecord.equipment_id == equipment.id,
                RepairRecord.report_date >= start_date,
                RepairRecord.report_date < end_date
            ).count()
            
            usage_rate = borrow_count / max(10, 1)
            
            stat = UsageStatistics(
                equipment_id=equipment.id,
                venue_id=equipment.venue_id,
                period_type=period_type,
                period_start=start_date,
                period_end=end_date,
                borrow_count=borrow_count,
                maintenance_count=maintenance_count,
                repair_count=repair_count,
                usage_rate=usage_rate
            )
            db.session.add(stat)
        
        db.session.commit()
        return True
    
    @staticmethod
    def export_to_excel(report_type, data, filename=None):
        if not EXCEL_AVAILABLE:
            return None, '请先安装 openpyxl: pip install openpyxl'
        
        wb = openpyxl.Workbook()
        ws = wb.active
        
        title_font = Font(bold=True, size=14)
        header_font = Font(bold=True)
        center_alignment = Alignment(horizontal='center', vertical='center')
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
        white_font = Font(bold=True, color='FFFFFF')
        
        titles = {
            'borrow': '器材借用统计报表',
            'repair': '维修频次统计报表',
            'consumable': '耗材消耗统计报表',
            'venue_ranking': '场馆使用排行报表',
            'allocation': '器材调配建议报表'
        }
        
        ws.title = titles.get(report_type, '报表')
        ws.cell(row=1, column=1, value=ws.title)
        ws.cell(row=1, column=1).font = title_font
        ws.cell(row=1, column=1).alignment = center_alignment
        
        if report_type == 'borrow' and data:
            headers = ['器材ID', '器材名称', '类别', '场馆', '借用次数', '借用人次']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=header)
                cell.font = white_font
                cell.fill = header_fill
                cell.alignment = center_alignment
                cell.border = thin_border
            
            for row_idx, item in enumerate(data, 4):
                ws.cell(row=row_idx, column=1, value=item['equipment_id']).border = thin_border
                ws.cell(row=row_idx, column=2, value=item['equipment_name']).border = thin_border
                ws.cell(row=row_idx, column=3, value=item['category']).border = thin_border
                ws.cell(row=row_idx, column=4, value=item['venue']).border = thin_border
                ws.cell(row=row_idx, column=5, value=item['borrow_count']).border = thin_border
                ws.cell(row=row_idx, column=6, value=item['borrower_count']).border = thin_border
        
        elif report_type == 'repair' and data:
            headers = ['器材ID', '器材名称', '类别', '场馆', '维修次数', '维修总费用']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=header)
                cell.font = white_font
                cell.fill = header_fill
                cell.alignment = center_alignment
                cell.border = thin_border
            
            for row_idx, item in enumerate(data, 4):
                ws.cell(row=row_idx, column=1, value=item['equipment_id']).border = thin_border
                ws.cell(row=row_idx, column=2, value=item['equipment_name']).border = thin_border
                ws.cell(row=row_idx, column=3, value=item['category']).border = thin_border
                ws.cell(row=row_idx, column=4, value=item['venue']).border = thin_border
                ws.cell(row=row_idx, column=5, value=item['repair_count']).border = thin_border
                ws.cell(row=row_idx, column=6, value=item['total_cost']).border = thin_border
        
        elif report_type == 'consumable' and data:
            headers = ['器材ID', '器材名称', '类别', '场馆', '当前库存', '最低库存', '使用次数', '采购单价', '是否低库存']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=header)
                cell.font = white_font
                cell.fill = header_fill
                cell.alignment = center_alignment
                cell.border = thin_border
            
            for row_idx, item in enumerate(data, 4):
                ws.cell(row=row_idx, column=1, value=item['equipment_id']).border = thin_border
                ws.cell(row=row_idx, column=2, value=item['equipment_name']).border = thin_border
                ws.cell(row=row_idx, column=3, value=item['category']).border = thin_border
                ws.cell(row=row_idx, column=4, value=item['venue']).border = thin_border
                ws.cell(row=row_idx, column=5, value=item['stock_quantity']).border = thin_border
                ws.cell(row=row_idx, column=6, value=item['min_stock_quantity']).border = thin_border
                ws.cell(row=row_idx, column=7, value=item['use_count']).border = thin_border
                ws.cell(row=row_idx, column=8, value=item['purchase_price']).border = thin_border
                ws.cell(row=row_idx, column=9, value='是' if item['is_low_stock'] else '否').border = thin_border
        
        elif report_type == 'venue_ranking' and data:
            headers = ['场馆ID', '场馆名称', '借用次数', '器材数量', '使用率']
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=3, column=col, value=header)
                cell.font = white_font
                cell.fill = header_fill
                cell.alignment = center_alignment
                cell.border = thin_border
            
            for row_idx, item in enumerate(data, 4):
                ws.cell(row=row_idx, column=1, value=item['venue_id']).border = thin_border
                ws.cell(row=row_idx, column=2, value=item['venue_name']).border = thin_border
                ws.cell(row=row_idx, column=3, value=item['borrow_count']).border = thin_border
                ws.cell(row=row_idx, column=4, value=item['equipment_count']).border = thin_border
                ws.cell(row=row_idx, column=5, value=f"{item['usage_rate']:.2%}").border = thin_border
        
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            ws.column_dimensions[column].width = max(max_length + 2, 15)
        
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f'{ws.title}_{timestamp}.xlsx'
        
        wb.save(filename)
        return filename, f'报表已导出到: {filename}'
