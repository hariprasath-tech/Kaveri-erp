"""
Forms for Kaveri Foods ERP Universal Data Import Center.
"""

from typing import Any

from django import forms

from apps.imports.models import ImportJob
from apps.imports.registry import ImportRegistry
from apps.imports.services import FileValidationService


class ImportFileUploadForm(forms.Form):
    """
    Step 1: Select category and upload .xlsx / .csv file.
    """

    category = forms.ChoiceField(
        widget=forms.Select(
            attrs={
                "id": "id_import_category",
                "class": "w-full rounded-md border border-line bg-surface px-3.5 py-2.5 text-sm text-ink focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
            }
        )
    )

    file = forms.FileField(
        widget=forms.FileInput(
            attrs={
                "id": "id_import_file",
                "accept": ".xlsx,.csv",
                "class": "sr-only",
            }
        )
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        active_cats = ImportRegistry.get_active_categories()
        self.fields["category"].choices = [
            (c.category_id, f"{c.name} ({c.module_group})") for c in active_cats
        ]

    def clean_file(self):
        uploaded_file = self.cleaned_data.get("file")
        if not uploaded_file:
            raise forms.ValidationError("Please select a spreadsheet or CSV file to upload.")

        is_valid, err_msg, detected_fmt = FileValidationService.validate_uploaded_file(uploaded_file)
        if not is_valid:
            raise forms.ValidationError(err_msg)

        self.detected_format = detected_fmt
        return uploaded_file


class ColumnMappingForm(forms.Form):
    """
    Step 2: Map detected sheet headers to category fields.
    """

    def __init__(
        self,
        category_cls: Any,
        detected_headers: list[str],
        pre_matched: dict[str, str],
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.category_cls = category_cls

        header_choices = [("", "-- Unmapped / Skip --")] + [
            (h, h) for h in detected_headers if h
        ]

        for import_field in category_cls.fields:
            field_name = import_field.name
            initial_val = pre_matched.get(field_name, "")
            req_marker = " *" if import_field.required else ""

            self.fields[field_name] = forms.ChoiceField(
                label=f"{import_field.label}{req_marker}",
                choices=header_choices,
                initial=initial_val,
                required=import_field.required,
                widget=forms.Select(
                    attrs={
                        "class": "w-full rounded-md border border-line bg-surface px-3 py-2 text-xs text-ink focus:border-emerald-700 focus:outline-none focus:ring-1 focus:ring-emerald-700 transition-colors",
                    }
                ),
            )


class DuplicatePolicyForm(forms.Form):
    """
    Step 4: Select duplicate record policy and confirm import execution.
    """

    duplicate_policy = forms.ChoiceField(
        choices=ImportJob.POLICY_CHOICES,
        initial=ImportJob.POLICY_SKIP,
        widget=forms.RadioSelect(
            attrs={
                "class": "text-emerald-700 focus:ring-emerald-700",
            }
        ),
    )
