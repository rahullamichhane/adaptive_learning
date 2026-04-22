from apps.teacher.models import Report

def notifications(request):
    """Add notification data to all templates for supervisor users"""
    if request.user.is_authenticated and request.user.role == 'supervisor':
        # Get recent reports sent to supervisor
        recent_reports = Report.objects.filter(
            recipient=request.user,
            is_sent=True
        ).order_by('-created_at')[:5]
        
        # Count unread reports (reports sent in last 24 hours)
        from django.utils import timezone
        from datetime import timedelta
        yesterday = timezone.now() - timedelta(days=1)
        unread_reports = Report.objects.filter(
            recipient=request.user,
            is_sent=True,
            created_at__gte=yesterday
        ).count()
        
        return {
            'recent_reports': recent_reports,
            'unread_reports': unread_reports,
        }
    return {}