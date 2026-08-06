# Gemini Parsing Test Cases — Arabic + English

Expected JSON outputs from the Gemini system prompt for each input.

---

## Financial Transactions

### TEST 1: English — Feed purchase
**Input:** `"buy 1000 KG food for 20000 EGP"`
```json
{
  "message_type": "financial",
  "type": "expense",
  "category": "feed",
  "fl_total_price": 20000,
  "fl_unit_price": 20,
  "fl_quantity": 1000,
  "fl_quantity_unit": "KG",
  "fl_item_count": null,
  "description": "Bought 1000 KG feed for 20000 EGP"
}
```

### TEST 2: Arabic — Feed purchase
**Input:** `"اشتريت ١٠٠٠ كيلو علف بـ ٢٠٠٠٠ جنيه"`
```json
{
  "message_type": "financial",
  "type": "expense",
  "category": "feed",
  "fl_total_price": 20000,
  "fl_unit_price": 20,
  "fl_quantity": 1000,
  "fl_quantity_unit": "KG",
  "fl_item_count": null,
  "description": "شراء ١٠٠٠ كيلو علف بـ ٢٠٠٠٠ جنيه"
}
```

### TEST 3: English — Sale with item count
**Input:** `"Sold 100 Kg, 110 EGP/kilo, 60 rabbit"`
```json
{
  "message_type": "financial",
  "type": "income",
  "category": "sales",
  "fl_total_price": 11000,
  "fl_unit_price": 110,
  "fl_quantity": 100,
  "fl_quantity_unit": "KG",
  "fl_item_count": 60,
  "description": "Sold 100 KG (60 rabbits) at 110 EGP/kg"
}
```

### TEST 4: Arabic — Sale (Egyptian colloquial)
**Input:** `"بعت ١٠٠ كيلو بـ ١١٠ جنيه للكيلو ٦٠ أرنب"`
```json
{
  "message_type": "financial",
  "type": "income",
  "category": "sales",
  "fl_total_price": 11000,
  "fl_unit_price": 110,
  "fl_quantity": 100,
  "fl_quantity_unit": "KG",
  "fl_item_count": 60,
  "description": "بيع ١٠٠ كيلو (٦٠ أرنب) بسعر ١١٠ جنيه/كيلو"
}
```

### TEST 5: English — Medicine (no quantity)
**Input:** `"buy medicine for 2000 EGP"`
```json
{
  "message_type": "financial",
  "type": "expense",
  "category": "medicine",
  "fl_total_price": 2000,
  "fl_unit_price": null,
  "fl_quantity": null,
  "fl_quantity_unit": null,
  "fl_item_count": null,
  "description": "Bought medicine for 2000 EGP"
}
```

### TEST 6: Arabic — Medicine
**Input:** `"شريت دوا بـ ٢٠٠٠ جنيه"`
```json
{
  "message_type": "financial",
  "type": "expense",
  "category": "medicine",
  "fl_total_price": 2000,
  "fl_unit_price": null,
  "fl_quantity": null,
  "fl_quantity_unit": null,
  "fl_item_count": null,
  "description": "شراء أدوية بـ ٢٠٠٠ جنيه"
}
```

### TEST 7: English — Missing price (error case)
**Input:** `"got someone to clean the farm"`
```json
{
  "message_type": "error",
  "error": "missing_price",
  "follow_up": "How much did you pay for the cleaning?"
}
```

### TEST 8: Arabic — Missing price (error case)
**Input:** `"جبت حد ينضف المزرعة"`
```json
{
  "message_type": "error",
  "error": "missing_price",
  "follow_up": "دفعت كام؟"
}
```

### TEST 9: Arabic — Feed in bags
**Input:** `"اشتريت ٢٠ شيكارة علف بـ ٨٠٠٠ جنيه"`
```json
{
  "message_type": "financial",
  "type": "expense",
  "category": "feed",
  "fl_total_price": 8000,
  "fl_unit_price": 400,
  "fl_quantity": 20,
  "fl_quantity_unit": "bags",
  "fl_item_count": null,
  "description": "شراء ٢٠ شيكارة علف بـ ٨٠٠٠ جنيه"
}
```

### TEST 10: Arabic (Egyptian) — Sale today
**Input:** `"باعت النهاردة ٥٠ كيلو بـ ١١٥ الكيلو"`
```json
{
  "message_type": "financial",
  "type": "income",
  "category": "sales",
  "fl_total_price": 5750,
  "fl_unit_price": 115,
  "fl_quantity": 50,
  "fl_quantity_unit": "KG",
  "fl_item_count": null,
  "description": "بيع ٥٠ كيلو بـ ١١٥ جنيه/كيلو"
}
```

---

## Breeding Events

### TEST 11: English — Mating
**Input:** `"mating rabbit 1A today"`
```json
{
  "message_type": "breeding",
  "event_type": "mating",
  "tag_id": "1A",
  "count": null,
  "dead_count": 0,
  "date": "2026-03-24"
}
```

### TEST 12: Arabic — Mating
**Input:** `"جوزت أرنبة ٢A النهاردة"`
```json
{
  "message_type": "breeding",
  "event_type": "mating",
  "tag_id": "2A",
  "count": null,
  "dead_count": 0,
  "date": "2026-03-24"
}
```

### TEST 13: English — Birth
**Input:** `"1A gave birth to 8 rabbits today"`
```json
{
  "message_type": "breeding",
  "event_type": "birth",
  "tag_id": "1A",
  "count": 8,
  "dead_count": 0,
  "date": "2026-03-24"
}
```

### TEST 14: Arabic — Birth with dead count
**Input:** `"٢A ولدت ٦ أحياء و ٢ ميتين النهاردة"`
```json
{
  "message_type": "breeding",
  "event_type": "birth",
  "tag_id": "2A",
  "count": 6,
  "dead_count": 2,
  "date": "2026-03-24"
}
```

### TEST 15: English — Weaning
**Input:** `"got 8 kids from 1A today"`
```json
{
  "message_type": "breeding",
  "event_type": "weaning",
  "tag_id": "1A",
  "count": 8,
  "dead_count": 0,
  "date": "2026-03-24"
}
```

### TEST 16: Arabic — Weaning
**Input:** `"فطمت ٦ من ٢A النهاردة"`
```json
{
  "message_type": "breeding",
  "event_type": "weaning",
  "tag_id": "2A",
  "count": 6,
  "dead_count": 0,
  "date": "2026-03-24"
}
```

### TEST 17: Arabic — Unknown/Unclear message
**Input:** `"الارنب تعبانة"`
```json
{
  "message_type": "unknown",
  "follow_up": "هل تريد تسجيل كشف بيطري؟ اكتب المبلغ اللي دفعته."
}
```
