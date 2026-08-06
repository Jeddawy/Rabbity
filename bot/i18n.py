STRINGS = {
    "en": {
        "welcome": (
            "Welcome to Rabbitry Manager!\n\n"
            "Use the menu below to manage your rabbit farm.\n"
            "/lang - Switch language"
        ),
        "lang_switched": "Language switched to English.",
        "main_menu": "Main Menu - Choose an option:",
        "btn_rabbits": "Rabbits",
        "btn_breeding": "Breeding",
        "btn_health": "Health",
        "btn_finance": "Finance",
        "btn_weight": "Weight",
        "btn_pedigree": "Pedigree",
        "btn_cages": "Cages",
        "btn_reports": "Reports",
        "btn_settings": "Settings",
        "btn_back": "Back",
        "btn_cancel": "Cancel",
        "btn_yes": "Yes",
        "btn_no": "No",
        # Rabbit management
        "rabbit_menu": "Rabbit Management:",
        "btn_add_rabbit": "Add Rabbit",
        "btn_list_rabbits": "List Rabbits",
        "btn_view_rabbit": "View Rabbit",
        "btn_edit_rabbit": "Edit Rabbit",
        "btn_delete_rabbit": "Delete Rabbit",
        "ask_tag": "Enter rabbit tag ID (e.g. 1A, B5):",
        "ask_gender": "Select gender:",
        "btn_male": "Male",
        "btn_female": "Female",
        "ask_breed": "Enter breed (or /skip):",
        "ask_birth_date": "Enter birth date (YYYY-MM-DD) or /skip:",
        "ask_weight": "Enter weight in KG (or /skip):",
        "ask_cage": "Select cage (or /skip):",
        "rabbit_added": "Rabbit {tag} added successfully!",
        "rabbit_not_found": "Rabbit not found.",
        "rabbit_exists": "A rabbit with this tag already exists.",
        "rabbit_deleted": "Rabbit {tag} deleted.",
        "rabbit_list_empty": "No rabbits found.",
        "rabbit_profile": (
            "Tag: {tag}\n"
            "Gender: {gender}\n"
            "Breed: {breed}\n"
            "Status: {status}\n"
            "Weight: {weight} kg\n"
            "Cage: {cage}\n"
            "Born: {birth_date}\n"
            "Age: {age}"
        ),
        # Cage management
        "cage_menu": "Cage Management:",
        "btn_add_cage": "Add Cage",
        "btn_list_cages": "List Cages",
        "ask_cage_label": "Enter cage label (e.g. 1A, 2B):",
        "ask_cage_zone": "Select zone:",
        "btn_production": "Production",
        "btn_fattening": "Fattening",
        "btn_quarantine": "Quarantine",
        "cage_added": "Cage {label} added!",
        "cage_exists": "Cage with this label already exists.",
        "cage_list_empty": "No cages found.",
        # Breeding
        "breeding_menu": "Breeding Management:",
        "btn_new_mating": "New Mating",
        "btn_record_birth": "Record Birth",
        "btn_record_weaning": "Record Weaning",
        "btn_pregnancy_check": "Pregnancy Check",
        "btn_active_pregnancies": "Active Pregnancies",
        "btn_breeding_history": "Breeding History",
        "ask_mother_tag": "Enter mother's tag ID:",
        "ask_father_tag": "Enter father's tag ID (or /skip):",
        "ask_mating_date": "Enter mating date (YYYY-MM-DD) or 'today':",
        "mating_recorded": (
            "Mating recorded for {mother}!\n"
            "Expected delivery: {expected}\n"
            "Pregnancy check: {check_date}"
        ),
        "ask_born_alive": "How many born alive?",
        "ask_born_dead": "How many born dead? (0 if none):",
        "birth_recorded": (
            "Birth recorded for {mother}!\n"
            "Alive: {alive}, Dead: {dead}\n"
            "Expected weaning: {weaning}"
        ),
        "ask_weaned_count": "How many weaned?",
        "weaning_recorded": (
            "Weaning recorded for {mother}!\n"
            "Weaned: {count}\n"
            "Re-mate reminder set for {remate_date}"
        ),
        "no_active_pregnancy": "No active pregnancy found for this rabbit.",
        "no_nursing_litter": "No nursing litter found for this rabbit.",
        "active_pregnancies_header": "Active Pregnancies:\n",
        "pregnancy_row": "{mother} - Due: {due} ({days}d remaining)",
        "no_active_pregnancies": "No active pregnancies.",
        "pregnancy_confirmed": "Pregnancy confirmed for {mother}!",
        "pregnancy_negative": "Pregnancy negative for {mother}. Session cancelled.",
        # Health
        "health_menu": "Health Records:",
        "btn_add_vaccination": "Add Vaccination",
        "btn_add_treatment": "Add Treatment",
        "btn_health_history": "Health History",
        "ask_health_rabbit_tag": "Enter rabbit tag ID:",
        "ask_vaccine_name": "Enter vaccine name:",
        "ask_next_dose_date": "Enter next dose date (YYYY-MM-DD) or /skip:",
        "vaccination_added": "Vaccination recorded for {tag}!",
        "ask_treatment_desc": "Describe the treatment/illness:",
        "ask_medication": "Enter medication (or /skip):",
        "treatment_added": "Treatment recorded for {tag}!",
        "health_history_empty": "No health records for this rabbit.",
        # Finance
        "finance_menu": "Financial Management:",
        "btn_add_income": "Add Income",
        "btn_add_expense": "Add Expense",
        "btn_financial_summary": "Summary",
        "ask_amount": "Enter amount (EGP):",
        "ask_category": "Select category:",
        "btn_feed": "Feed",
        "btn_medicine": "Medicine",
        "btn_sales": "Sales",
        "btn_utility": "Utility",
        "btn_labor": "Labor",
        "btn_equipment": "Equipment",
        "btn_other": "Other",
        "ask_description": "Enter description (or /skip):",
        "income_added": "Income of {amount} EGP recorded!",
        "expense_added": "Expense of {amount} EGP recorded!",
        "financial_summary": (
            "Financial Summary ({period}):\n"
            "Income: {income} EGP\n"
            "Expenses: {expenses} EGP\n"
            "Net: {net} EGP"
        ),
        # Weight
        "weight_menu": "Weight Tracking:",
        "btn_log_weight": "Log Weight",
        "btn_weight_history": "Weight History",
        "ask_weight_value": "Enter weight in KG:",
        "weight_logged": "Weight {weight} kg logged for {tag}!",
        "weight_history_empty": "No weight records for this rabbit.",
        # Pedigree
        "pedigree_menu": "Pedigree & Lineage:",
        "btn_view_pedigree": "View Pedigree",
        "btn_view_offspring": "View Offspring",
        "ask_pedigree_tag": "Enter rabbit tag ID:",
        "pedigree_header": "Pedigree for {tag}:",
        "no_pedigree": "No pedigree data available.",
        "offspring_header": "Offspring of {tag}:",
        "no_offspring": "No offspring found.",
        # Notifications
        "notif_kindling": "Rabbit {tag} is due to give birth in {days} days! (Expected: {date})",
        "notif_weaning": "Litter from {tag} is ready for weaning in {days} days! (Expected: {date})",
        "notif_remate": "Rabbit {tag} is ready for re-mating! Weaned {days} days ago.",
        "notif_pregnancy_check": "Time for pregnancy check on {tag}! (Mated: {date})",
        "notif_vaccination": "Vaccination due for {tag}: {vaccine} (Due: {date})",
        "notif_daily_summary": (
            "Daily Farm Summary:\n"
            "Total rabbits: {total}\n"
            "Active pregnancies: {pregnancies}\n"
            "Nursing litters: {nursing}\n"
            "Today's income: {income} EGP\n"
            "Today's expenses: {expenses} EGP"
        ),
        # Reports
        "reports_menu": "Reports:",
        "btn_farm_overview": "Farm Overview",
        "btn_monthly_report": "Monthly Report",
        "btn_breeding_report": "Breeding Report",
        "farm_overview": (
            "Farm Overview:\n"
            "Total rabbits: {total}\n"
            "  Males: {males}\n"
            "  Females: {females}\n"
            "  Growing: {growing}\n"
            "Active pregnancies: {pregnancies}\n"
            "Nursing litters: {nursing}\n"
            "Total cages: {cages}\n"
            "Occupied cages: {occupied}"
        ),
        "invalid_input": "Invalid input. Please try again.",
        "invalid_date": "Invalid date format. Use YYYY-MM-DD.",
        "invalid_number": "Please enter a valid number.",
        "operation_cancelled": "Operation cancelled.",
        "error": "An error occurred. Please try again.",
    },
    "ar": {
        "welcome": (
            "!Rabbitry Manager\n\n"
            "استخدم القائمة لادارة مزرعة الارانب.\n"
            "/lang - تغيير اللغة"
        ),
        "lang_switched": "تم تغيير اللغة الى العربية.",
        "main_menu": "القائمة الرئيسية - اختر:",
        "btn_rabbits": "الارانب",
        "btn_breeding": "التزاوج",
        "btn_health": "الصحة",
        "btn_finance": "المالية",
        "btn_weight": "الوزن",
        "btn_pedigree": "النسب",
        "btn_cages": "الاقفاص",
        "btn_reports": "التقارير",
        "btn_settings": "الاعدادات",
        "btn_back": "رجوع",
        "btn_cancel": "الغاء",
        "btn_yes": "نعم",
        "btn_no": "لا",
        # Rabbit management
        "rabbit_menu": "ادارة الارانب:",
        "btn_add_rabbit": "اضافة ارنب",
        "btn_list_rabbits": "عرض الارانب",
        "btn_view_rabbit": "عرض ارنب",
        "btn_edit_rabbit": "تعديل ارنب",
        "btn_delete_rabbit": "حذف ارنب",
        "ask_tag": "ادخل رقم الارنب (مثال: 1A, B5):",
        "ask_gender": "اختر الجنس:",
        "btn_male": "ذكر",
        "btn_female": "انثى",
        "ask_breed": "ادخل السلالة (او /skip):",
        "ask_birth_date": "ادخل تاريخ الميلاد (YYYY-MM-DD) او /skip:",
        "ask_weight": "ادخل الوزن بالكيلو (او /skip):",
        "ask_cage": "اختر القفص (او /skip):",
        "rabbit_added": "تمت اضافة الارنب {tag} بنجاح!",
        "rabbit_not_found": "الارنب غير موجود.",
        "rabbit_exists": "ارنب بهذا الرقم موجود بالفعل.",
        "rabbit_deleted": "تم حذف الارنب {tag}.",
        "rabbit_list_empty": "لا توجد ارانب.",
        "rabbit_profile": (
            "الرقم: {tag}\n"
            "الجنس: {gender}\n"
            "السلالة: {breed}\n"
            "الحالة: {status}\n"
            "الوزن: {weight} كجم\n"
            "القفص: {cage}\n"
            "تاريخ الميلاد: {birth_date}\n"
            "العمر: {age}"
        ),
        # Cage
        "cage_menu": "ادارة الاقفاص:",
        "btn_add_cage": "اضافة قفص",
        "btn_list_cages": "عرض الاقفاص",
        "ask_cage_label": "ادخل رقم القفص (مثال: 1A, 2B):",
        "ask_cage_zone": "اختر المنطقة:",
        "btn_production": "انتاج",
        "btn_fattening": "تسمين",
        "btn_quarantine": "حجر",
        "cage_added": "تمت اضافة القفص {label}!",
        "cage_exists": "قفص بهذا الرقم موجود بالفعل.",
        "cage_list_empty": "لا توجد اقفاص.",
        # Breeding
        "breeding_menu": "ادارة التزاوج:",
        "btn_new_mating": "تسجيل تزاوج",
        "btn_record_birth": "تسجيل ولادة",
        "btn_record_weaning": "تسجيل فطام",
        "btn_pregnancy_check": "فحص الحمل",
        "btn_active_pregnancies": "الحمل النشط",
        "btn_breeding_history": "سجل التزاوج",
        "ask_mother_tag": "ادخل رقم الام:",
        "ask_father_tag": "ادخل رقم الاب (او /skip):",
        "ask_mating_date": "ادخل تاريخ التزاوج (YYYY-MM-DD) او 'today':",
        "mating_recorded": (
            "تم تسجيل التزاوج للارنب {mother}!\n"
            "الولادة المتوقعة: {expected}\n"
            "فحص الحمل: {check_date}"
        ),
        "ask_born_alive": "كم عدد المواليد الاحياء؟",
        "ask_born_dead": "كم عدد المواليد الميتة؟ (0 اذا لا يوجد):",
        "birth_recorded": (
            "تم تسجيل الولادة للارنب {mother}!\n"
            "احياء: {alive}، ميتة: {dead}\n"
            "الفطام المتوقع: {weaning}"
        ),
        "ask_weaned_count": "كم عدد المفطومين؟",
        "weaning_recorded": (
            "تم تسجيل الفطام للارنب {mother}!\n"
            "المفطومين: {count}\n"
            "تذكير اعادة التزاوج: {remate_date}"
        ),
        "no_active_pregnancy": "لا يوجد حمل نشط لهذا الارنب.",
        "no_nursing_litter": "لا يوجد خلفة قيد الرضاعة لهذا الارنب.",
        "active_pregnancies_header": "الحمل النشط:\n",
        "pregnancy_row": "{mother} - الولادة: {due} ({days} يوم متبقي)",
        "no_active_pregnancies": "لا يوجد حمل نشط.",
        "pregnancy_confirmed": "تم تأكيد الحمل للارنب {mother}!",
        "pregnancy_negative": "الحمل سلبي للارنب {mother}. تم الغاء الجلسة.",
        # Health
        "health_menu": "السجلات الصحية:",
        "btn_add_vaccination": "اضافة تطعيم",
        "btn_add_treatment": "اضافة علاج",
        "btn_health_history": "السجل الصحي",
        "ask_health_rabbit_tag": "ادخل رقم الارنب:",
        "ask_vaccine_name": "ادخل اسم التطعيم:",
        "ask_next_dose_date": "ادخل تاريخ الجرعة القادمة (YYYY-MM-DD) او /skip:",
        "vaccination_added": "تم تسجيل التطعيم للارنب {tag}!",
        "ask_treatment_desc": "صف العلاج/المرض:",
        "ask_medication": "ادخل الدواء (او /skip):",
        "treatment_added": "تم تسجيل العلاج للارنب {tag}!",
        "health_history_empty": "لا توجد سجلات صحية لهذا الارنب.",
        # Finance
        "finance_menu": "الادارة المالية:",
        "btn_add_income": "اضافة دخل",
        "btn_add_expense": "اضافة مصروف",
        "btn_financial_summary": "ملخص",
        "ask_amount": "ادخل المبلغ (جنيه):",
        "ask_category": "اختر الفئة:",
        "btn_feed": "علف",
        "btn_medicine": "ادوية",
        "btn_sales": "مبيعات",
        "btn_utility": "مرافق",
        "btn_labor": "عمالة",
        "btn_equipment": "معدات",
        "btn_other": "اخرى",
        "ask_description": "ادخل الوصف (او /skip):",
        "income_added": "تم تسجيل دخل {amount} جنيه!",
        "expense_added": "تم تسجيل مصروف {amount} جنيه!",
        "financial_summary": (
            "الملخص المالي ({period}):\n"
            "الدخل: {income} جنيه\n"
            "المصروفات: {expenses} جنيه\n"
            "الصافي: {net} جنيه"
        ),
        # Weight
        "weight_menu": "تتبع الوزن:",
        "btn_log_weight": "تسجيل وزن",
        "btn_weight_history": "سجل الوزن",
        "ask_weight_value": "ادخل الوزن بالكيلو:",
        "weight_logged": "تم تسجيل الوزن {weight} كجم للارنب {tag}!",
        "weight_history_empty": "لا توجد سجلات وزن لهذا الارنب.",
        # Pedigree
        "pedigree_menu": "النسب والسلالة:",
        "btn_view_pedigree": "عرض النسب",
        "btn_view_offspring": "عرض الذرية",
        "ask_pedigree_tag": "ادخل رقم الارنب:",
        "pedigree_header": "نسب الارنب {tag}:",
        "no_pedigree": "لا توجد بيانات نسب.",
        "offspring_header": "ذرية الارنب {tag}:",
        "no_offspring": "لا توجد ذرية.",
        # Notifications
        "notif_kindling": "الارنب {tag} ستلد خلال {days} ايام! (المتوقع: {date})",
        "notif_weaning": "خلفة الارنب {tag} جاهزة للفطام خلال {days} ايام! (المتوقع: {date})",
        "notif_remate": "الارنب {tag} جاهزة لاعادة التزاوج! فطمت منذ {days} ايام.",
        "notif_pregnancy_check": "موعد فحص الحمل للارنب {tag}! (تزاوجت: {date})",
        "notif_vaccination": "موعد تطعيم الارنب {tag}: {vaccine} (التاريخ: {date})",
        "notif_daily_summary": (
            "ملخص المزرعة اليومي:\n"
            "اجمالي الارانب: {total}\n"
            "الحمل النشط: {pregnancies}\n"
            "الخلفات الرضيعة: {nursing}\n"
            "دخل اليوم: {income} جنيه\n"
            "مصروفات اليوم: {expenses} جنيه"
        ),
        # Reports
        "reports_menu": "التقارير:",
        "btn_farm_overview": "نظرة عامة",
        "btn_monthly_report": "تقرير شهري",
        "btn_breeding_report": "تقرير التزاوج",
        "farm_overview": (
            "نظرة عامة على المزرعة:\n"
            "اجمالي الارانب: {total}\n"
            "  ذكور: {males}\n"
            "  اناث: {females}\n"
            "  نامية: {growing}\n"
            "الحمل النشط: {pregnancies}\n"
            "الخلفات الرضيعة: {nursing}\n"
            "اجمالي الاقفاص: {cages}\n"
            "الاقفاص المشغولة: {occupied}"
        ),
        "invalid_input": "ادخال غير صحيح. حاول مرة اخرى.",
        "invalid_date": "تنسيق التاريخ غير صحيح. استخدم YYYY-MM-DD.",
        "invalid_number": "ادخل رقم صحيح.",
        "operation_cancelled": "تم الغاء العملية.",
        "error": "حدث خطأ. حاول مرة اخرى.",
    },
}

# User language preferences (telegram_id -> lang)
_user_langs: dict[int, str] = {}


def get_lang(user_id: int) -> str:
    return _user_langs.get(user_id, "ar")


def set_lang(user_id: int, lang: str):
    _user_langs[user_id] = lang


def t(user_id: int, key: str, **kwargs) -> str:
    lang = get_lang(user_id)
    text = STRINGS.get(lang, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))
    if kwargs:
        return text.format(**kwargs)
    return text
