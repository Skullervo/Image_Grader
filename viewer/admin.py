from django.contrib import admin
from .models import AnatomySession, ImagePair, ComparisonSession, ImageComparison, SmartComparison, ComparisonProgress, EloRatingSession, EloComparison


@admin.register(AnatomySession)
class AnatomySessionAdmin(admin.ModelAdmin):
    list_display = ['id', 'main_category', 'sub_category', 'created_at']
    list_filter = ['main_category', 'sub_category', 'created_at']
    search_fields = ['main_category', 'sub_category', 'anatomy_path']
    readonly_fields = ['created_at']


@admin.register(ImagePair)
class ImagePairAdmin(admin.ModelAdmin):
    list_display = ['id', 'anatomy_session', 'slice_number']
    list_filter = ['anatomy_session__main_category', 'anatomy_session__sub_category']
    search_fields = ['image_1_path', 'image_2_path']


@admin.register(ComparisonSession)
class ComparisonSessionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'created_at', 'completed_at', 'is_completed', 'comparison_count']
    list_filter = ['is_completed', 'created_at', 'completed_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at']
    
    def comparison_count(self, obj):
        return obj.imagecomparison_set.count()
    comparison_count.short_description = 'Vertailuja'


@admin.register(ImageComparison)
class ImageComparisonAdmin(admin.ModelAdmin):
    list_display = ['id', 'comparison_session', 'anatomy_session', 'slice_number', 'winner', 'comparison_time']
    list_filter = ['winner', 'comparison_time', 'anatomy_session__main_category']
    search_fields = ['anatomy_session__main_category', 'anatomy_session__sub_category']
    readonly_fields = ['comparison_time']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('comparison_session__user', 'anatomy_session')


@admin.register(SmartComparison)
class SmartComparisonAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'anatomy_type', 'winner_image_id', 'loser_image_id', 'is_inferred', 'created_at']
    list_filter = ['is_inferred', 'anatomy_type', 'created_at']
    search_fields = ['user__username', 'winner_image_id', 'loser_image_id']
    readonly_fields = ['created_at']


@admin.register(ComparisonProgress)
class ComparisonProgressAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'anatomy_type', 'direct_comparisons_made', 'inferred_comparisons', 'completion_percentage']
    list_filter = ['anatomy_type', 'last_updated']
    search_fields = ['user__username']
    readonly_fields = ['last_updated']


@admin.register(EloRatingSession)
class EloRatingSessionAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'anatomy_type', 'comparison_count', 'is_converged', 'created_at']
    list_filter = ['is_converged', 'anatomy_type', 'created_at']
    search_fields = ['user__username']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(EloComparison)
class EloComparisonAdmin(admin.ModelAdmin):
    list_display = ['id', 'session', 'folder_1_key', 'folder_2_key', 'winner_key', 'rating_change_display', 'created_at']
    list_filter = ['winner_key', 'created_at', 'session__anatomy_type']
    search_fields = ['session__user__username', 'folder_1_key', 'folder_2_key']
    readonly_fields = ['created_at']
    
    def rating_change_display(self, obj):
        return f"{obj.folder_1_key}: {obj.folder_1_change:+.1f}, {obj.folder_2_key}: {obj.folder_2_change:+.1f}"
    rating_change_display.short_description = 'Rating Changes'
