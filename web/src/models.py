from django.db import models

class TargetImage(models.Model):
    name = models.CharField(max_length=100)
    
    def __str__(self):
        return self.name

class ScanReport(models.Model):
    # This automatically creates 'target_image_id' in PostgreSQL
    target_image = models.ForeignKey(TargetImage, on_delete=models.CASCADE)
    
    # auto_now_add=True automatically sets the time to "now" when the report is created
    time_im = models.DateTimeField(auto_now_add=True)
    
    total_vulnerabilities = models.IntegerField(default=0)

    def __str__(self):
        return f"Report for {self.target_image.name}"

class Vulnerability(models.Model):
    # This automatically creates 'scan_report_id' in PostgreSQL
    scan_report = models.ForeignKey(ScanReport, on_delete=models.CASCADE)
    
    name = models.CharField(max_length=100)
    
    # null=True allows this field to be empty before the AI generates the fix
    fix_code = models.TextField(null=True, blank=True)

    def __str__(self):
        return self.name