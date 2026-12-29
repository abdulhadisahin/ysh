"""Authoritative human-facing report tokens; frozen codes stay unchanged internally."""
import re
from engineering.precision import format_scientific
from i18n.translator import Translator
from i18n.messages_tr import MESSAGES as TR
from reporting.equations import SUBSCRIPT_WORDS as SHARED_SUBSCRIPT_WORDS
from i18n.catalog_text import catalog_text

USER_SOURCE_KEYS=('report.not_recorded','source.state.manual','library2.manual_user','formula2.source_type.USER_INPUT',
 'formula2.verification_status.USER_SUPPLIED','formula2.reason.USER_INPUT','formula2.override.USER_INPUT','message.manual_source')

LABELS={'Vfuel':'field.fuel_capacity','Qpump':'field.pump_capacity','Vtransfer':'transfer.design.volume',
 'tdef':'transfer.design.target_time','Qgerekli':'word.transfer.average','Qtulumba':'transfer.design.pump_capacity',
 'ttransfer':'word.transfer.time'}
# Internal symbol -> (base letter, subscript word per language). Shown as real subscripts in Word.
SYMBOL_PARTS={'Vfuel':('V',{'tr':'yakıt','en':'fuel'}),'Qpump':('Q',{'tr':'tulumba','en':'pump'}),
 'Vtransfer':('V',{'tr':'transfer','en':'transfer'}),'tdef':('t',{'tr':'hedef','en':'target'}),
 'Qgerekli':('Q',{'tr':'gerekli','en':'required'}),'Qtulumba':('Q',{'tr':'tulumba','en':'pump'}),
 'ttransfer':('t',{'tr':'transfer','en':'transfer'})}
# One list of subscript words for the display equations and the Word symbol columns; the
# Turkish-named transfer symbols (Qgerekli, tdef, ...) are added here.
SUBSCRIPT_WORDS={**SHARED_SUBSCRIPT_WORDS,'transfer':{'tr':'transfer','en':'transfer'},
 'def':{'tr':'hedef','en':'target'},'gerekli':{'tr':'gerekli','en':'required'},'tulumba':{'tr':'tulumba','en':'pump'}}
_WORDS='|'.join(sorted(SUBSCRIPT_WORDS,key=len,reverse=True))
# any single base letter (optionally with a bar) followed by a subscript word: σallow, Cfoam, Ktotal, Qwater, ...
SYMBOL_TOKEN=re.compile(r'(?<![A-Za-z])([A-Za-zσΔ]\u0304?)('+_WORDS+r')(?![A-Za-z])')
# Whole symbols that the display equations typeset with a subscript.
WHOLE_SYMBOLS={'s0':('s','0'),'da':('d','a'),'pc':('p','c'),'Di':('D','i'),'hf':('h','f'),'hL':('h','L'),'he':('h','e'),
 'Hs':('H','s'),'Hgeo':('H','geo'),'HEgeo':('H','Egeo'),'hhat':('h','hat'),'PE':('P','E'),'Pb':('P','b'),'ENPYm':('ENPY','m'),
 'NPSHr':('NPSH','r'),'CHW':('C','HW'),'rHW':('r','HW'),'ΔpHW':('Δp','HW')}
# Symbols that may also stand inside a substitution line (single letters like da, pc stay out: they read as words).
TEXT_SYMBOL=re.compile(r'(?<![A-Za-z])('+'|'.join(sorted((k for k in WHOLE_SYMBOLS if len(k)>=3 or k=='Di'),key=len,reverse=True))+r')(?![A-Za-z])')
GENERIC_TOKEN=re.compile(r'(?<![A-Za-z])([QDV])(m³/s|m³/h|i)(?![A-Za-z])')
UNIT_ONLY=re.compile(r'\((?:m³/h|m³|h)\)')
UNIT_LEAD=re.compile(r'\((?:m³/h|m³|h),\s*')

def symbol_segments(text,language):
    """Split text into (string, is_subscript) runs; internal English symbols become localized subscripts."""
    text=str(text if text is not None else '');out=[];position=0
    if text in WHOLE_SYMBOLS:
        base,sub=WHOLE_SYMBOLS[text]
        if text=='NPSHr' and language=='tr':base,sub='ENPY','g'
        return [(base,False),(sub,True)]
    matches=sorted([(m.start(),m.end(),m.group(1),SUBSCRIPT_WORDS[m.group(2)].get(language,m.group(2))) for m in SYMBOL_TOKEN.finditer(text)]+
                   [(m.start(),m.end(),m.group(1),m.group(2)) for m in GENERIC_TOKEN.finditer(text)]+
                   [(m.start(),m.end())+(('ENPY','g') if m.group(1)=='NPSHr' and language=='tr' else WHOLE_SYMBOLS[m.group(1)]) for m in TEXT_SYMBOL.finditer(text)])
    for start,end,base,sub in matches:
        if start<position:continue
        if start>position:out.append((text[position:start],False))
        out.append((base,False));out.append((sub,True));position=end
    if position<len(text):out.append((text[position:],False))
    return out

def clean_label(text):
    """Drop internal symbols and bare unit parentheses that the table already shows in its own columns."""
    text=str(text)
    for symbol in SYMBOL_PARTS:text=re.sub(r'(?<!\w)'+symbol+r'(?!\w)','',text)
    text=UNIT_ONLY.sub('',text);text=UNIT_LEAD.sub('(',text)
    text=re.sub(r'\(\s*\)','',text);text=re.sub(r'\s+',' ',text).strip()
    return text

PREFIXES=('engineering.status.','engineering.verification.','engineering.method.','engineering.nature.',
 'formula2.source_type.','formula2.verification_status.','formula2.reason.','formula2.classification.',
 'discharge.pipe.status.','pipe.status.','transfer.design.status.','fire.ui.source.')
STATUS_KEYS={}
for prefix in PREFIXES:
    for key in TR:
        code=key.removeprefix(prefix)
        if key.startswith(prefix) and re.fullmatch(r'[A-Z][A-Z0-9_]*',code):STATUS_KEYS.setdefault(code,key)
STATUS_KEYS.update({'MANUAL':'source.state.manual','LINKED':'source.state.linked','OVERRIDE':'word.manual_override',
 'STALE':'source.state.stale','USER_INPUT':'formula2.source_type.USER_INPUT','USER_SUPPLIED':'source.state.manual','DESIGN':'word.transfer.design',
 'EMPIRICAL':'word.transfer.empirical','VOLUME':'word.volume_mode','MASS':'word.mass_mode',
 'MATCH':'report.rule.match','RULE_NOT_CONFIGURED':'formula2.check.NOT_CONFIGURED','BLOCKED_APPLICABILITY':'center.status.BLOCKED',
 'INFO':'word.status.info','WARNING':'word.status.warning','ERROR':'word.status.error','BLOCKED':'word.status.blocked',
 'CRITICAL':'word.status.critical','SUCCESS':'word.status.success','OUT_OF_RANGE':'word.status.out_of_range','SOURCE_REQUIRED':'word.source_required',
 'VERIFIED':'formula2.verification_status.VERIFIED','UNVERIFIED':'formula2.verification_status.UNVERIFIED',
 'PARTIALLY_VERIFIED':'formula2.verification_status.PARTIALLY_VERIFIED',
 'PROJECT':'engineering.status.LINKED','PROJECT_LINKED':'engineering.status.LINKED',
 'LINKED_STALE':'discharge.pipe.status.LINKED_STALE','RECOMMENDED_RANGE':'engineering.nature.RECOMMENDED_RANGE',
 'HARD_LIMIT':'engineering.nature.HARD_LIMIT','D243_CRITERION':'engineering.nature.D243_CRITERION',
 'DERIVED_MIDPOINT':'engineering.method.DERIVED_MIDPOINT','SOURCE_NOMINAL':'engineering.method.SOURCE_NOMINAL',
 'LIMITED_APPLICABILITY':'engineering.verification.LIMITED_APPLICABILITY','RECOMMENDATION':'engineering.verification.RECOMMENDATION'})

LOCAL_PATH=re.compile(r'(?:[A-Za-z]:[\\/]|\\\\)[^\n;<>]*')


class ReportLanguage:
    def __init__(self,language):
        self.language=language;self.tr=Translator(language).translate
    def redact(self,value):
        """Replace local file-system paths (drive or UNC) so a report never discloses them."""
        return LOCAL_PATH.sub(self.tr('report.redacted'),str(value))
    def status(self,code):
        key=STATUS_KEYS.get(str(code),'word.unknown_status')
        return self.tr(key)
    def text(self,value):
        text=self.redact(value)
        for code in sorted(STATUS_KEYS,key=len,reverse=True):
            text=re.sub(r'(?<![\w])'+re.escape(code)+r'(?![\w])',lambda match,code=code:self.status(code),text)
        for symbol,key in LABELS.items():
            label=clean_label(self.tr(key))
            text=re.sub(r'(?<!\w)'+re.escape(symbol)+r'(?!\w)',lambda match,label=label:label,text)
        # SourceReference rows previously printed code + translated text. Keep one human label.
        text=' · '.join(catalog_text(self.tr,part) for part in text.split(' · '))
        for separator in (' · ',' - '):
            parts=text.split(separator);seen=set();result=[]
            for part in parts:
                if part.casefold() not in seen:result.append(part);seen.add(part.casefold())
            text=separator.join(result)
        return text
    def label(self,label,symbol='',unit=''):
        label=re.sub(r'\s*\((?:'+'|'.join(re.escape(x) for x in (symbol,unit) if x)+r')\)\s*',' ',label) if symbol or unit else label
        return self.text(clean_label(label))
    def number(self,value):
        if isinstance(value,bool):return self.tr('library2.yes' if value else 'library2.no')
        if isinstance(value,(int,float)):
            if 0<abs(value)<1e-4:return format_scientific(value,3,',' if self.language=='tr' else '.')
            if 0<abs(value)<.01:text=f'{value:.4g}'
            else:
                digits=len(str(int(abs(value)))) if abs(value)>=1 else 0
                places=max(2,4-digits);text=f'{value:.{places}f}'
                while places>2 and text.endswith('0'):text=text[:-1];places-=1
            return text.replace('.',',') if self.language=='tr' else text
        return self.text(value)
    def source(self,value):
        """A value the user entered, or one with no recorded origin, shows '-' (the user knows it is theirs)."""
        text=self.text(value) if value not in (None,'') else ''
        own={self.tr(key).casefold() for key in USER_SOURCE_KEYS}
        parts=[part.strip() for part in text.split(' · ') if part.strip()]
        missing=self.tr('word.source_required').casefold();stale=self.tr('source.state.stale').casefold()
        parts=[' - '.join(piece for piece in part.split(' - ') if piece.strip().casefold()!=stale) for part in parts]
        parts=[part for part in parts if part];text=' · '.join(parts)
        pieces=[piece.strip().casefold() for part in parts for piece in part.split(' - ')]
        return '-' if not parts or missing in pieces or all(part.casefold() in own for part in parts) else text
    def unwanted(self,text):
        """A line that only says a source is missing or a result is out of date: the screen shows it, the report does not."""
        shown=str(text).casefold()
        return any(note in shown for note in ('kaynak gerekli','kaynak doğrulaması gerekli','güncel değil','source required','verified source','source verification is required','stale'))
    def plain(self,value):
        """User-entered or catalog names: never rewritten as status codes."""
        return self.redact(value)
    def severity(self,code):
        colors={'WARNING':'yellow','OUT_OF_RANGE':'red','ERROR':'red','BLOCKED':'red','CRITICAL':'black'}
        prefix=self.tr('word.color.'+colors[code])+' — ' if code in colors else ''
        return prefix+self.status(code)


def basis_explanations(payload,language):
    ui=ReportLanguage(language);tr=ui.tr;paragraphs=[]
    for key,value in payload.get('fluid_conditions',{}).items():
        if value is not None:paragraphs.append(tr('hydro.condition.'+key)+': '+(str(value).replace('.',',') if language=='tr' else str(value)))
    for item in payload.get('values',()):
        ref=item['reference'];name=ui.text(ref.get('name') or payload.get('fluid') or '')
        if item.get('pending'):paragraphs.append(tr('engineering.pending')+': '+ui.status('SOURCE_REQUIRED' if item['pending'].get('default_value') is None else 'LINKED'))
        if ref.get('record_kind')=='OPERATING_POINT':
            for field,key in (('reference_temperature_c','temperature_c'),('reference_salinity_g_kg','salinity_g_kg'),('reference_pressure_mpa','pressure_mpa')):
                if ref.get(field) is not None:
                    value=str(ref[field]).replace('.',',') if language=='tr' else str(ref[field])
                    paragraphs.append(tr('engineering.reference')+' / '+tr('hydro.condition.'+key)+': '+value)
        property_name=tr('engineering.property.'+ref['property_name']);unit=ref.get('unit','')
        low,high=ref.get('source_min'),ref.get('source_max');temperature=ref.get('reference_temperature_c')
        default,used=ref.get('default_value'),item.get('used_value')
        if low is not None and high is not None:
            paragraphs.append(tr('word.explain.range',name=name,property=property_name.lower(),low=ui.number(low),high=ui.number(high),unit=unit,
                temperature=tr('word.explain.temperature',value=ui.number(temperature)) if temperature is not None else ''))
        if ref.get('default_method')=='DERIVED_MIDPOINT' and low is not None and high is not None and default is not None:
            paragraphs.append(tr('word.explain.midpoint',default=ui.number(default),unit=unit) if ref.get('source_nominal') is None else tr('word.explain.default',default=ui.number(default),unit=unit))
        elif default is not None:paragraphs.append(tr('word.explain.default',default=ui.number(default),unit=unit))
        if used is not None and item.get('use_role')=='REFERENCE_ONLY':
            paragraphs.append(tr('hydro.reference_only')+': '+ui.number(used)+' '+unit)
        elif used is not None:
            paragraphs.append(tr('word.explain.override' if item.get('status')=='OVERRIDE' else 'word.explain.used',used=ui.number(used),unit=unit))
        from engineering.source_verification import evidence_rows
        paragraphs.extend(label+': '+value for label,value in evidence_rows(ref.get('source_evidence'),tr))
    for rule in payload.get('rules',()):
        from engineering.source_verification import evidence_rows
        paragraphs.extend(label+': '+value for label,value in evidence_rows(rule.get('source_evidence'),tr))
    return tuple(paragraphs)
