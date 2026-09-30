from django.models import models


class TargetImage(models.model):
    name = models.models.CharField(_(""), max_length=100)
    def __init__(self,name):
        self.name = name


class ScanReport(models.model):
    target_image_id = models.models.IntegerField((""))
    time_im = models.models.TimeField((""), auto_now=False, auto_now_add=False)
    total_vulnarabilities = models.models.IntegerField((""))
    def __init__(self,target_img):
        self.target_image_id = target_img

class Vulnerabilies(models.model):
    scanrport_id = models.models.IntegerField((""))
    name = models.models.CharField((""), max_length=100)
    fix_code = models.models.TextField((""))
    def __init__(self,scanreport_id,name):
        self.scanrport_id = scanreport_id
        self.name = name
        

