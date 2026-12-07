from django.contrib import admin
from .models import Lab, LabTask, LabSession


class LabTaskInline(admin.TabularInline):
    model = LabTask
    extra = 1
    fields = ('order', 'title', 'instruction', 'hint', 'starter_code', 'validation_rule')


@admin.register(Lab)
class LabAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'lab_type', 'difficulty', 'is_published', 'order')
    list_filter = ('category', 'lab_type', 'difficulty', 'is_published')
    search_fields = ('title', 'slug', 'summary')
    prepopulated_fields = {'slug': ('title',)}
    inlines = [LabTaskInline]


@admin.register(LabSession)
class LabSessionAdmin(admin.ModelAdmin):
    list_display = ('lab', 'user', 'anon_key', 'updated_at')
    list_filter = ('lab',)
