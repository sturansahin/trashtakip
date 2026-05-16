"""
Akıllı Belediye – Analytics Servisi
Dashboard metrikleri, raporlar ve istatistikler
"""
import logging
from datetime import datetime, date, timedelta
from sqlalchemy import func, case, and_
from app import db
from models.truck import Truck
from models.driver import Driver
from models.assignment import Assignment
from models.collection import Collection
from models.route import Route

logger = logging.getLogger(__name__)


def get_dashboard_stats():
    """Dashboard ana metrikleri."""
    today = date.today()
    yesterday = today - timedelta(days=1)

    # Aktif araç sayısı
    active_trucks = Truck.query.filter_by(status='active').count()
    total_trucks = Truck.query.count()

    # Arızalı araç sayısı
    broken_trucks = Truck.query.filter_by(status='broken').count()

    # Bugünkü görevler
    today_assignments = Assignment.query.filter_by(assignment_date=today).count()
    completed_today = Assignment.query.filter_by(
        assignment_date=today, status='completed'
    ).count()

    # Bugünkü toplam çöp (ton)
    today_weight = db.session.query(
        func.coalesce(func.sum(Collection.collected_weight), 0)
    ).join(Assignment).filter(
        Assignment.assignment_date == today
    ).scalar()

    # Dünkü çöp (karşılaştırma için)
    yesterday_weight = db.session.query(
        func.coalesce(func.sum(Collection.collected_weight), 0)
    ).join(Assignment).filter(
        Assignment.assignment_date == yesterday
    ).scalar()

    # Değişim oranı
    if yesterday_weight > 0:
        weight_change_pct = round(
            ((today_weight - yesterday_weight) / yesterday_weight) * 100, 1
        )
    else:
        weight_change_pct = 0

    return {
        'active_trucks': active_trucks,
        'total_trucks': total_trucks,
        'broken_trucks': broken_trucks,
        'today_assignments': today_assignments,
        'completed_today': completed_today,
        'today_weight_kg': round(today_weight, 1),
        'today_weight_ton': round(today_weight / 1000, 1),
        'weight_change_pct': weight_change_pct,
        'truck_statuses': _get_truck_status_distribution()
    }


def get_daily_collections(days=30):
    """Son N gün çöp toplama trendi."""
    start_date = date.today() - timedelta(days=days)

    results = db.session.query(
        func.date(Collection.collection_time).label('tarih'),
        func.sum(Collection.collected_weight).label('toplam_kg')
    ).filter(
        Collection.collection_time >= start_date
    ).group_by(
        func.date(Collection.collection_time)
    ).order_by(
        func.date(Collection.collection_time)
    ).all()

    return [
        {
            'date': str(row.tarih),
            'total_kg': round(row.toplam_kg, 1) if row.toplam_kg else 0
        }
        for row in results
    ]


def get_district_stats():
    """İlçe bazlı toplama istatistikleri."""
    results = db.session.query(
        Route.district,
        func.count(func.distinct(Assignment.assignment_id)).label('gorev_sayisi'),
        func.coalesce(func.sum(Collection.collected_weight), 0).label('toplam_kg'),
        func.coalesce(func.avg(Collection.collected_weight), 0).label('ortalama_kg')
    ).join(
        Assignment, Route.route_id == Assignment.route_id
    ).outerjoin(
        Collection, Assignment.assignment_id == Collection.assignment_id
    ).group_by(Route.district).order_by(
        func.sum(Collection.collected_weight).desc()
    ).all()

    return [
        {
            'district': row.district,
            'assignment_count': row.gorev_sayisi,
            'total_kg': round(row.toplam_kg, 1),
            'avg_kg': round(row.ortalama_kg, 1)
        }
        for row in results
    ]


def get_report_summary(from_date=None, to_date=None):
    """Tarih aralığına göre detaylı rapor."""
    if not from_date:
        from_date = date.today() - timedelta(days=30)
    if not to_date:
        to_date = date.today()

    # Toplam istatistikler
    base_query = Assignment.query.filter(
        Assignment.assignment_date.between(from_date, to_date)
    )

    total_assignments = base_query.count()
    completed = base_query.filter_by(status='completed').count()
    cancelled = base_query.filter_by(status='cancelled').count()

    total_kg = db.session.query(
        func.coalesce(func.sum(Collection.collected_weight), 0)
    ).join(Assignment).filter(
        Assignment.assignment_date.between(from_date, to_date)
    ).scalar()

    # Top şoförler
    top_drivers = db.session.query(
        Driver.name,
        func.count(Assignment.assignment_id).label('gorev_sayisi'),
        func.coalesce(func.sum(Collection.collected_weight), 0).label('toplam_kg')
    ).join(
        Assignment, Driver.driver_id == Assignment.driver_id
    ).outerjoin(
        Collection, Assignment.assignment_id == Collection.assignment_id
    ).filter(
        Assignment.assignment_date.between(from_date, to_date)
    ).group_by(Driver.driver_id).order_by(
        func.sum(Collection.collected_weight).desc()
    ).limit(10).all()

    # Top kamyonlar
    top_trucks = db.session.query(
        Truck.plate,
        Truck.model,
        func.count(Assignment.assignment_id).label('gorev_sayisi'),
        func.coalesce(func.sum(Collection.collected_weight), 0).label('toplam_kg')
    ).join(
        Assignment, Truck.truck_id == Assignment.truck_id
    ).outerjoin(
        Collection, Assignment.assignment_id == Collection.assignment_id
    ).filter(
        Assignment.assignment_date.between(from_date, to_date)
    ).group_by(Truck.truck_id).order_by(
        func.sum(Collection.collected_weight).desc()
    ).limit(10).all()

    return {
        'period': {
            'from': str(from_date),
            'to': str(to_date)
        },
        'total_kg': round(total_kg, 1),
        'total_assignments': total_assignments,
        'completed_assignments': completed,
        'cancelled_assignments': cancelled,
        'completion_rate': round(
            (completed / total_assignments * 100) if total_assignments > 0 else 0, 1
        ),
        'top_districts': get_district_stats(),
        'top_drivers': [
            {
                'name': d.name,
                'assignments': d.gorev_sayisi,
                'total_kg': round(d.toplam_kg, 1)
            }
            for d in top_drivers
        ],
        'top_trucks': [
            {
                'plate': t.plate,
                'model': t.model,
                'assignments': t.gorev_sayisi,
                'total_kg': round(t.toplam_kg, 1)
            }
            for t in top_trucks
        ]
    }


def _get_truck_status_distribution():
    """Araç durum dağılımı."""
    results = db.session.query(
        Truck.status,
        func.count(Truck.truck_id).label('count')
    ).group_by(Truck.status).all()

    return {row.status: row.count for row in results}
