/**
 * Kaveri Foods Order-to-Audit ERP — Assistant Lexicon & Entity Normalizer.
 * Provides context-aware phonetic biasing, terminology mapping, and
 * Tamil/Thanglish/English canonicalization for high-noise food manufacturing environments.
 */

(function (root, factory) {
  if (typeof define === 'function' && define.amd) {
    define([], factory);
  } else if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.KaveriLexicon = factory();
  }
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  // 1. Core ERP Product, Raw Material, Unit & Supplier Lexicon
  const KAVERI_PRODUCTS = [
    { code: 'FG-001', name: 'Traditional Butter Murukku 200g', shortName: 'Butter Murukku', variants: ['butter murukku', 'vennai murukku', 'butter muruku', 'murukku 200g', 'பட்டா் முறுக்கு', 'முறுக்கு'] },
    { code: 'FG-002', name: 'Special Ribbon Pakoda 200g', shortName: 'Ribbon Pakoda', variants: ['ribbon pakoda', 'ribbon pakada', 'nada murukku', 'ribbon pagoda', 'ரிப்பன் பக்கோடா', 'பக்கோடா'] },
    { code: 'FG-003', name: 'Spicy Kara Boondi 200g', shortName: 'Kara Boondi', variants: ['kara boondi', 'kaara boondi', 'spicy boondi', 'கார பூந்தி', 'பூந்தி'] },
    { code: 'FG-004', name: 'Madras Mixture Special 250g', shortName: 'Madras Mixture', variants: ['madras mixture', 'special mixture', 'mixture 250g', 'மெட்ராஸ் மிக்சர்', 'மிக்சர்'] },
    { code: 'FG-005', name: 'Crispy Thattai 200g', shortName: 'Thattai', variants: ['thattai', 'thatai', 'தட்டை'] },
    { code: 'FG-006', name: 'Traditional Seedai 200g', shortName: 'Seedai', variants: ['seedai', 'uppu seedai', 'சீடை'] },
    { code: 'FG-007', name: 'Fine Oma Podi 200g', shortName: 'Oma Podi', variants: ['oma podi', 'omapodi', 'omam podi', 'ஓமப்பொடி'] },
    { code: 'FG-008', name: 'Handmade Kai Murukku 150g', shortName: 'Kai Murukku', variants: ['kai murukku', 'manapparai murukku', 'கை முறுக்கு'] }
  ];

  const KAVERI_RAW_MATERIALS = [
    { code: 'RM-001', name: 'Premium Raw Rice Flour', shortName: 'Rice Flour', variants: ['rice flour', 'arisi maavu', 'pacharisi maavu', 'raw rice flour', 'அரிசி மாவு', 'மாவு'] },
    { code: 'RM-002', name: 'Washed Urad Dal Flour', shortName: 'Urad Flour', variants: ['urad flour', 'ulundhu maavu', 'urad dal flour', 'உளுந்து மாவு', 'உளுந்து'] },
    { code: 'RM-003', name: 'Roasted Bengal Gram Flour', shortName: 'Gram Flour', variants: ['bengal gram', 'pottukadalai maavu', 'kadalai maavu', 'besan', 'கடலை மாவு'] },
    { code: 'RM-004', name: 'Refined Sunflower Oil', shortName: 'Cooking Oil', variants: ['sunflower oil', 'refined oil', 'cooking oil', 'ennai', 'எண்ணெய்'] },
    { code: 'RM-005', name: 'Pure Asafoetida (Hing)', shortName: 'Hing', variants: ['asafoetida', 'hing', 'perungayam', 'பெருங்காயம்'] },
    { code: 'RM-006', name: 'White Sesame Seeds', shortName: 'Sesame', variants: ['sesame seeds', 'white sesame', 'vellai ellu', 'ellu', 'எள்ளு'] },
    { code: 'RM-007', name: 'Guntur Red Chilli Powder', shortName: 'Chilli Powder', variants: ['chilli powder', 'milagai thool', 'red chilli', 'மிளகாய் தூள்'] },
    { code: 'RM-008', name: 'Refined Iodized Salt', shortName: 'Salt', variants: ['iodized salt', 'uppu', 'salt', 'உப்பு'] }
  ];

  const KAVERI_UNITS = [
    { code: 'KG', name: 'Kilograms', aliases: ['kg', 'kgs', 'kilo', 'kilos', 'kilogram', 'kilograms', 'கிலோ'] },
    { code: 'PKT', name: 'Packets', aliases: ['pkt', 'pkts', 'packet', 'packets', 'pack', 'packs', 'பாக்கெட்'] },
    { code: 'BAG', name: 'Bags (50kg)', aliases: ['bag', 'bags', 'mootai', 'muttai', 'சாக்கு', 'மூட்டை'] },
    { code: 'GM', name: 'Grams', aliases: ['gm', 'gms', 'gram', 'grams', 'கிராம்'] },
    { code: 'LTR', name: 'Litres', aliases: ['ltr', 'ltrs', 'litre', 'litres', 'லிட்டர்'] },
    { code: 'BOX', name: 'Master Box', aliases: ['box', 'boxes', 'carton', 'cartons', 'பெட்டி'] }
  ];

  // 2. Tamil & Thanglish Number & Currency Parsers
  const TAMIL_NUMBERS = {
    'onnu': 1, 'ondru': 1, 'one': 1, 'ஒன்று': 1, 'ஒன்னு': 1,
    'rendu': 2, 'irandu': 2, 'two': 2, 'இரண்டு': 2, 'ரெண்டு': 2,
    'moonu': 3, 'moondru': 3, 'three': 3, 'மூன்று': 3, 'மூணு': 3,
    'naalu': 4, 'naangu': 4, 'four': 4, 'நான்கு': 4, 'நாலு': 4,
    'anju': 5, 'aindhu': 5, 'five': 5, 'ஐந்து': 5, 'அஞ்சு': 5,
    'aaru': 6, 'six': 6, 'ஆறு': 6,
    'ezhu': 7, 'seven': 7, 'ஏழு': 7,
    'ettu': 8, 'eight': 8, 'எட்டு': 8,
    'onbadhu': 9, 'onbathu': 9, 'nine': 9, 'ஒன்பது': 9,
    'pathu': 10, 'ten': 10, 'பத்து': 10,
    'irubadhu': 20, 'iruvathu': 20, 'twenty': 20, 'இருபது': 20,
    'muppadhu': 30, 'muppathu': 30, 'thirty': 30, 'முப்பது': 30,
    'naarpadhu': 40, 'narpathu': 40, 'forty': 40, 'நாற்பது': 40,
    'aimbadhu': 50, 'aimbathu': 50, 'fifty': 50, 'ஐம்பது': 50,
    'nooru': 100, 'nuru': 100, 'hundred': 100, 'நூறு': 100,
    'aayiram': 1000, 'ayiram': 1000, 'thousand': 1000, 'ஆயிரம்': 1000,
    'latcham': 100000, 'lakh': 100000, 'லட்சம்': 100000,
    'kodi': 10000000, 'crore': 10000000, 'கோடி': 10000000
  };

  // 3. Wake Word Patterns ("Hey Dragon", "Dragon", "ஹே டிராகன்")
  const WAKE_WORD_PATTERNS = [
    /\bhey\s+dragon\b/i,
    /\bhay\s+dragon\b/i,
    /\bhai\s+dragon\b/i,
    /\bhey\s+drag\b/i,
    /\bdragon\b/i,
    /\bஹே\s*டிராகன்\b/i,
    /\bடிராகன்\b/i
  ];

  // 4. Sensitive Intent Identification (Requires explicit user confirmation)
  const SENSITIVE_INTENTS = [
    'STOCK_ADJUSTMENT',
    'CREATE_INWARD',
    'ISSUE_MATERIAL',
    'APPROVE_MOVEMENT',
    'RESET_PASSWORD',
    'EXPORT_DATABASE'
  ];

  /**
   * Detects wake word in incoming transcript.
   * Returns { detected: boolean, cleanedTranscript: string }
   */
  function detectWakeWord(transcript) {
    if (!transcript) return { detected: false, cleanedTranscript: '' };
    const lower = transcript.trim();
    for (const pattern of WAKE_WORD_PATTERNS) {
      if (pattern.test(lower)) {
        const cleaned = lower.replace(pattern, '').trim();
        return { detected: true, cleanedTranscript: cleaned };
      }
    }
    return { detected: false, cleanedTranscript: lower };
  }

  /**
   * Matches spoken words against Kaveri ERP products and materials.
   */
  function matchEntity(input) {
    if (!input) return null;
    const lower = input.toLowerCase();

    // Check Finished Goods
    for (const item of KAVERI_PRODUCTS) {
      for (const variant of item.variants) {
        if (lower.includes(variant)) {
          return { type: 'PRODUCT', code: item.code, name: item.name, matched: variant };
        }
      }
    }

    // Check Raw Materials
    for (const item of KAVERI_RAW_MATERIALS) {
      for (const variant of item.variants) {
        if (lower.includes(variant)) {
          return { type: 'RAW_MATERIAL', code: item.code, name: item.name, matched: variant };
        }
      }
    }

    // Check Units
    for (const unit of KAVERI_UNITS) {
      for (const alias of unit.aliases) {
        const regex = new RegExp(`\\b${alias}\\b`, 'i');
        if (regex.test(lower)) {
          return { type: 'UNIT', code: unit.code, name: unit.name, matched: alias };
        }
      }
    }

    return null;
  }

  /**
   * Normalizes Thanglish / Tamil speech-to-text input to canonical ERP English phrasing.
   * e.g. "Butter murukku stock evlo irukku" -> "What is current stock balance of Butter Murukku?"
   * e.g. "Anandha Bhavan balance check pannunga" -> "Check balance for Anandha Bhavan"
   */
  function canonicalizeTranscript(rawText) {
    if (!rawText) return '';
    let text = rawText.trim();

    // Remove filler sounds and speech artifacts
    text = text.replace(/\b(umm|uhh|ah|err|appa|pa)\b/gi, '').replace(/\s+/g, ' ');

    // Normalize Tamil/Thanglish question words
    text = text.replace(/\b(evlo|evvalo|ethana|ethanai)\s+irukku\b/gi, 'what is stock level of');
    text = text.replace(/\b(irukaa|irukka)\b/gi, 'available');
    text = text.replace(/\b(vilai|rate|vilai evlo)\b/gi, 'price');
    text = text.replace(/\b(kudunga|podunga|pannunga)\b/gi, '');
    text = text.replace(/\b(vanthurukku|inward)\b/gi, 'received stock');
    text = text.replace(/\b(panam|baaki|balance)\b/gi, 'outstanding balance');

    // Replace colloquial unit terms with standardized units
    text = text.replace(/\b(kilo|kilos|kilogram|kilograms)\b/gi, 'KG');
    text = text.replace(/\b(packet|packets|pkt|pkts)\b/gi, 'PKT');
    text = text.replace(/\b(mootai|muttai|saakku)\b/gi, 'BAG (50kg)');

    return text.trim();
  }

  /**
   * Classifies user query into actionable ERP Intents with sensitivity scoring.
   */
  function classifyIntent(text) {
    const lower = text.toLowerCase();

    // 1. Stock / Inventory Level Query
    if (lower.includes('stock') || lower.includes('available') || lower.includes('balance') || lower.includes('இருப்பு')) {
      return {
        intent: 'STOCK_QUERY',
        isSensitive: false,
        requiresConfirmation: false,
        description: 'Check physical stock quantities in plant warehouses.'
      };
    }

    // 2. Customer Outstanding Balance / Receivables
    if (lower.includes('customer') || lower.includes('dealer') || lower.includes('credit') || lower.includes('due') || lower.includes('outstanding')) {
      return {
        intent: 'CUSTOMER_RECEIVABLE_QUERY',
        isSensitive: false,
        requiresConfirmation: false,
        description: 'Inspect retailer ledger balance and credit limit.'
      };
    }

    // 3. Batch Manufacturing & Expiry
    if (lower.includes('batch') || lower.includes('lot') || lower.includes('expiry') || lower.includes('manufacturing')) {
      return {
        intent: 'BATCH_QUERY',
        isSensitive: false,
        requiresConfirmation: false,
        description: 'Review active production lot codes and shelf-life.'
      };
    }

    // 4. Valuation & Audit
    if (lower.includes('valuation') || lower.includes('audit') || lower.includes('reconciliation') || lower.includes('asset value')) {
      return {
        intent: 'VALUATION_QUERY',
        isSensitive: true,
        requiresConfirmation: false,
        description: 'Inspect live weighted average stock valuation.'
      };
    }

    // 5. Stock Inward Receipt (Action)
    if (lower.includes('receive') || lower.includes('inward') || lower.includes('grn') || lower.includes('po receipt')) {
      return {
        intent: 'CREATE_INWARD',
        isSensitive: true,
        requiresConfirmation: true,
        description: 'Post raw material inward goods receipt note into inventory.'
      };
    }

    // 6. Stock Issue to Production (Action)
    if (lower.includes('issue') || lower.includes('consume') || lower.includes('mixing') || lower.includes('flour issue')) {
      return {
        intent: 'ISSUE_MATERIAL',
        isSensitive: true,
        requiresConfirmation: true,
        description: 'Record raw material consumption voucher to production floor.'
      };
    }

    // 7. General Assistant Chat
    return {
      intent: 'GENERAL_ERP_QUERY',
      isSensitive: false,
      requiresConfirmation: false,
      description: 'General system walkthrough or navigation assistance.'
    };
  }

  return {
    KAVERI_PRODUCTS,
    KAVERI_RAW_MATERIALS,
    KAVERI_UNITS,
    TAMIL_NUMBERS,
    WAKE_WORD_PATTERNS,
    detectWakeWord,
    matchEntity,
    canonicalizeTranscript,
    classifyIntent
  };
});
