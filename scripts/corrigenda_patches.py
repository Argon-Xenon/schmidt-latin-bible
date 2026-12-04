"""Schmidt 1708 Corrigenda (phys 1763), applied as a deterministic patch step inside build_all.py.
Each entry: (book dir, book name, chapter, verse, errata text as printed, before, after, kind, note)
kind: 'apply'   replace `before` (must occur exactly once in the verse) with `after`
      'already' text already has the corrected reading; `before` = the string that must be present
      'flag'    cannot be placed / ambiguous: nothing changed, logged for review
      'summary' patch in the omitted chapter-summary store (before/after inside the summary of that chapter)
`before` may be a list of alternatives (first one found is used)."""
import re, sys
sys.path.insert(0,'/workspace/schmidt-latin-bible/scripts')
import build_books as BB

CHH=re.compile(r"^##\s+(?:\([^)]*\)\s*)?(?:CAP\.?|CAPUT|PSALMUS|PSALM\.?)\s+([IVXLC.]+)",re.I)
VST=re.compile(r"^(?:\[[a-z]\]\s*)?[\[(]?(\d+)([.:,;]?)\s")

def E(d,b,c,v,err,before,after,kind='apply',note=''): return dict(dir=d,book=b,ch=c,v=v,entry=err,before=before,after=after,kind=kind,note=note)
OT,AP,NT='OT','Apocrypha','NT'
P=[
E(OT,'Genesis',11,6,'XI, 6. pro Deus leg. Jehovah.','Dixitque DEUS;','Dixitque JEHOVAH;'),
E(OT,'Genesis',44,34,'XLIV, 34. pro descend. ascend.','descenderim','ascenderim'),
E(OT,'Deuteronomy',3,5,'III, 5. (erant urbes)','hæ (erant) urbes','hæ (erant urbes)',note='closing parenthesis moved: italic supplied words "erant urbes"'),
E(OT,'Deuteronomy',4,21,'IV, 21. in terram.','(in) terram bonam','in terram bonam',note='"in" is roman, not italic/parenthesised'),
E(OT,'Deuteronomy',4,38,'38. post tuas, add. ad adducendum te.','ante facies tuas, ad dandum','ante facies tuas, ad adducendum te, ad dandum'),
E(OT,'Deuteronomy',6,20,'VI, 20. & statuta.','Testimonia, statuta, & judicia','Testimonia, & statuta, & judicia'),
E(OT,'Deuteronomy',7,23,'VII, 23. conturbabit eos.','conturbabit conturbatione','conturbabit eos conturbatione'),
E(OT,'Deuteronomy',11,1,'XI, 1. statuta Ejus.','& statuta & judicia Ejus','& statuta Ejus & judicia Ejus',note='interpreted: "Ejus" added after statuta'),
E(OT,'Deuteronomy',14,16,'XIV, 16. noctua.','noctua','noctua','already'),
E(OT,'Deuteronomy',14,29,'29. vidua, qui.',['vidua,\nin portis','vidua, in portis'],'vidua, qui in portis'),
E(OT,'Deuteronomy',19,5,'XIX, 5. cum ex. gr.','','','flag','ambiguous: text reads "Cùm (ex. gr.) venerit cum socio"; errata gives "cum ex. gr." without parentheses and without accent; cannot tell whether only the accent/parentheses change or the order. Not applied.'),
E(OT,'Deuteronomy',20,8,'XX, 8. lin. penult. liquefcat.','liquefaciat','liquescat',note='errata prints "liquefcat" = liqueſcat = liquescat (long s)'),
E(OT,'Deuteronomy',20,15,'15. non erunt.','non (erunt)','non erunt',note='parentheses removed'),
E(OT,'Deuteronomy',20,20,'20. non sit.','non (sit)','non sit',note='parentheses removed'),
E(OT,'Deuteronomy',22,3,'XXII, 3. (tu verò.','','','flag','ambiguous: errata shows only an opening parenthesis before "tu verò"; extent of the italic/bracketed words not stated. Not applied.'),
E(OT,'Deuteronomy',22,17,'17. expandentque.','expandetque','expandentque'),
E(OT,'Deuteronomy',26,4,'XXVI, 4. pro ejus l. tuâ.','è manu ejus','è manu tuâ'),
E(OT,'Deuteronomy',28,11,'XXIIX, 11. daturum tibi.','daturum illis','daturum tibi'),
E(OT,'Deuteronomy',29,10,'XXIX. 10. (Item)','10. Item, infans','10. (Item) infans',note='interpreted: italic supplied word "(Item)", comma dropped'),
E(OT,'Deuteronomy',31,8,'XXXI, 8. enim est.','enim (est) incedens','enim est incedens',note='parentheses removed'),
E(OT,'Judges',16,19,'JUDIC. XVI, 19. genibus suis.','super genibus,','super genibus suis,'),
E(OT,'1-Samuel',2,25,'1. SAM. II, 25. (quæ) populo meo ?','','','flag','not placed: neither "populo meo" nor "(quæ)" occurs in 2:24-25 of Schmidt\'s text as transcribed (2:24 ends "facitis populum JEHOVÆ").'),
E(OT,'1-Samuel',13,6,'XIII, 6. se populus.','','','flag','not placed: where "se populus" belongs is unclear in "nam premebatur (operis & tributis) populus; ideò occultarunt se in speluncas".'),
E(OT,'1-Samuel',14,6,'XIV, 6. pro Jehovam l. Jehovah.','JEHOVAH nobis','JEHOVAH nobis','already',note='text already has JEHOVAH (no JEHOVAM in the verse)'),
E(OT,'1-Samuel',17,52,'XVII, 52. post &, lin. penult. add. usque ad Gath &.','vallis, & usque ad portas','vallis, & usque ad Gath & usque ad portas'),
E(OT,'2-Samuel',5,4,'2. SAM. V, 4. pro (&) leg. &.','(&) [c] quadraginta','& [c] quadraginta'),
E(OT,'2-Samuel',5,23,'23. venito.','& venite illis','& venito illis'),
E(OT,'2-Samuel',16,23,'XVI, 23. pro Jehovæ leg. Dei.','verbum JEHOVÆ','verbum DEI'),
E(OT,'Psalms',12,5,'PSALM. XII, 5. pro & leg. (&)','','','flag','not placed: no "&" in Ps 12:5 of the text ("labia nostra nobiscum (stabunt,) quis Dominus nobis?"); the "(&)" in this Psalm is not in verse 5.'),
E(OT,'Psalms',17,9,'XVII, 9. pro meam leg. (meam)','animam meam circumdant','animam (meam) circumdant'),
E(OT,'Psalms',63,33,'LXIII, 33. Selah.','','','flag','not placed: Psalm 63 has no verse 33 (printed numeral probably LXIIX). Ps 68:33 already ends "Selah." as printed.'),
E(OT,'Psalms',74,22,'LXXIV, 22. pro Jehovah l. Deus.','Surge (itaque,) JEHOVAH, litiga','Surge (itaque,) DEUS, litiga'),
E(OT,'Isaiah',6,11,'ESA. VI, 11. pro in iis l. (in iis)','ut non sit in iis homo','ut non sit (in iis) homo'),
E(OT,'Isaiah',58,3,'LVIII, 3. post ecce add. (inquam)','Ecce in die','Ecce (inquam) in die'),
E(OT,'Zephaniah',3,2,'ZEPHAN. III, 1. pro Domino l. Jehovah.','in Domino non confisa','in JEHOVAH non confisa','apply',note='APPLIED AT 3:2: errata cites III,1 but the only "Domino" in the passage is in 3:2 (verse numbering of the errata is off by one).'),
E(AP,'Judith',2,10,'JUDITH. II, 10. pro meæ l. eorum.','castigationis meæ','castigationis eorum'),
E(AP,'Judith',8,15,'VIII, 15. pro vos l. nos.','adjuvare vos','adjuvare nos'),
E(AP,'Judith',12,4,'XII, 4. pro mea l. tua.','vivit anima mea','vivit anima tua',note='"mea" occurs twice in the verse (anima mea / manum meam); read as the Vulgate "vivit anima tua"'),
E(AP,'Additions-to-Esther',14,5,'ESTH. XIV, 5. feceris ipsis.','& feceris, quæcunque','& feceris ipsis, quæcunque'),
E(AP,'Additions-to-Esther',15,8,'XV, 8. throno suo.','de throno, &','de throno suo, &'),
E(AP,'Sirach',11,10,'SIRACH. 11, 10. pr. Domini l. Ejus.','','','flag','not placed: "Domini" does not occur in Sir 11:10 (it occurs in 11:4, 12, 15, 19, 24); verse number or book position of the entry is uncertain.'),
E(AP,'Sirach',16,2,'XVI, 2. pr. nisi l. ni sit.','nisi timor Domini','ni sit timor Domini'),
E(AP,'Sirach',41,7,'XLI, 7. pr. qui l. quia.','liberi, qui propter','liberi, quia propter'),
E(AP,'1-Maccabees',2,3,'1. MACC. II, 3. Simon.','Simeon vocatus','Simon vocatus'),
E(AP,'1-Maccabees',4,5,'IV, 5. pr. me l. nobis.','fugiunt hi à me','fugiunt hi à nobis'),
E(AP,'1-Maccabees',4,32,'32. eorum, &.','roboris eorum, commoveantur','roboris eorum, & commoveantur'),
E(AP,'1-Maccabees',10,52,'X, 52. pro ejus l. nostram.','regionem ejus','regionem nostram'),
E(AP,'1-Maccabees',15,15,'XV, 15. ipsum, Româ.','qui apud ipsum, habentes','qui apud ipsum, Româ habentes'),
E(AP,'2-Maccabees',1,18,'2. MACC. I, 18. Chaslevo.','Chassevo','Chaslevo'),
E(AP,'2-Maccabees',15,31,'XV, 31. pro templum l. altare.','ante templum constituens','ante altare constituens'),
E(AP,'3-Maccabees',7,17,'3. MACC. VII, 17. Ptolemaida.','Ptolemaida','Ptolemaida','already'),
E(NT,'Matthew',6,18,'MATTHÆI. VI, 18. (cœlesti,) qui','(cœlesti) in occulto','(cœlesti,) qui in occulto',note='interpreted: comma inside the italic parenthesis and "qui" inserted'),
E(NT,'Matthew',20,23,'XX, 23. quidem meum.','','','flag','ambiguous: errata gives "quidem meum" (lower-case m); text reads "Poculum quidem bibetis ... non (jam) Meum est dare". Not clear what changes. Not applied.'),
E(NT,'Matthew',24,47,'XXIV, 47. dico vobis.','dico, quòd','dico vobis, quòd'),
E(NT,'Mark',1,7,'MARCI. I, 7. hoc) dicens;','(in summâ hoc dicens;)','(in summâ hoc) dicens;',note='closing parenthesis moved'),
E(NT,'Mark',5,6,'V, 6. Jesum.','Videns autem JESUS procul','Videns autem JESUM procul'),
E(NT,'Mark',6,4,'VI, 4. & in domo.','inter cognatos, in domo suâ','inter cognatos, & in domo suâ'),
E(NT,'Mark',12,28,'XII, 28. pro tentavit l. interrogavit.','tentavit Ipsum','interrogavit Ipsum'),
E(NT,'Mark',14,65,'XIV, 65. & colaphis.','faciem Ipsius, colaphis','faciem Ipsius, & colaphis'),
E(NT,'Mark',15,2,'XV, 2. Tune es.','Tune Rex','Tune es Rex'),
E(NT,'Mark',15,32,'32. videamus & credamus.','ut videamus.','ut videamus & credamus.'),
E(NT,'Mark',15,43,'43. lin. penult. audens.','(qui) audiens intravit','(qui) audens intravit'),
E(NT,'Luke',2,41,'LUCA. II, 4. pro Secund. consuetud. l. quotannis.','secundùm consuetudinem Hierosolymam','quotannis Hierosolymam','apply',note='APPLIED AT 2:41: errata cites II,4 (digit dropped); "secundùm consuetudinem" occurs in 2:41.'),
E(NT,'Luke',6,17,'VI, 17. & maritima.','Jerusalem, maritima','Jerusalem, & maritima'),
E(NT,'Luke',7,21,'VII, 21. & cæcis.','malis, cœcis','malis, & cœcis',note='errata prints "cæcis"; the text keeps the page spelling cœcis'),
E(NT,'Luke',11,11,'XI, 11. pro non l. num.','piscem non pro pisce','piscem num pro pisce'),
E(NT,'Luke',11,43,'43. pro nobis l. vobis.','Væ nobis','Væ vobis'),
E(NT,'Luke',12,18,'XII, 18. horrea mea.','destruam horrea, &','destruam horrea mea, &'),
E(NT,'Luke',12,25,'25. cubitum unum.','staturam suam cubitum?','staturam suam cubitum unum?'),
E(NT,'Luke',13,9,'XIII, 9. excindes.','excindas','excindes'),
E(NT,'Luke',16,11,'XVI, 11. omnia etiam.','','','flag','not placed: "omnia etiam" does not fit Luke 16:11 as transcribed ("quis verum vobis concredet?"); position unclear.'),
E(NT,'Luke',24,47,'XXIV, 47. prædicari.','Et prædicare','Et prædicari'),
E(NT,'John',9,33,'JOH. IX, 33. pro hoc l. hic.','Si hoc non','Si hic non'),
E(NT,'John',11,17,'XI, 17. dies jam.','quatuor dies habentem','quatuor dies jam habentem'),
E(NT,'John',14,21,'XIV, 21. post Me add. qui verò diligit Me.','qui diligit Me, diligetur','qui diligit Me, qui verò diligit Me, diligetur'),
E(NT,'John',19,16,'XIX, 16. tradidit.','tradit Ipsum','tradidit Ipsum'),
E(NT,'Acts',14,23,'ACT. XIV, 23. pro cum l. cum.','','','flag','ambiguous: "pro cum l. cum" differs only in an accent/italic that the transcription cannot show ("cum jejuniis" / "cùm"); not applied.'),
E(NT,'Acts',20,24,'XX, 24. pro nullis l. nullius. & post animam add. meam','Sed nullis rationem habeo, neque facio animam pretiosam','Sed nullius rationem habeo, neque facio animam meam pretiosam'),
E(NT,'Acts',24,0,'XXIV. in summar. l. discedens.','Romam descendens','Romam discedens','summary',note='chapter summary (stored in ocr/work/summaries, omitted from the text)'),
E(NT,'Acts',27,10,'XXVII, 10. pro in l. &.','sed in animarum','sed & animarum'),
E(NT,'Acts',27,44,'44. pro alias l. alios.','alios quidem','alios quidem','already'),
E(NT,'Acts',28,15,'XXIIX, 15. egit Deo.','gratias egit, &','gratias egit Deo, &'),
E(NT,'Romans',3,8,'ROM. III, 8. pro quidem l. quidam.','dicunt quidem','dicunt quidam'),
E(NT,'Romans',4,9,'IV, 9. circumcisionémne.','circumcisionemne','circumcisionémne'),
E(NT,'Romans',9,30,'IX, 30. quæ non perseq.','quæ persequebantur','quæ non persequebantur'),
E(NT,'Romans',11,26,'XI, 26. pro sil. sic.','Et si totus','Et sic totus'),
E(NT,'1-Corinthians',5,0,'1. COR. V. in summar. pro facta l. facti.','In II. facta pœna','In II. facti pœna','summary',note='chapter summary'),
E(NT,'1-Corinthians',13,1,'XIII, 1. factus.','factum sum','factus sum'),
E(NT,'1-Corinthians',15,1,'XV, 1. pro etam l. etiam.','etiam statis','etiam statis','already'),
E(NT,'2-Corinthians',5,5,'2. COR. V, 5. pro vos l. nos.','præparavit vos','præparavit nos'),
E(NT,'2-Corinthians',5,19,'19. pro vobis l. nobis.','posuit in vobis','posuit in nobis'),
E(NT,'2-Corinthians',7,9,'VII. 9. post quia add. tristitia affecti estis, sed quod.','non quia tristitia affecti estis in','non quia tristitia affecti estis, sed quod tristitia affecti estis in'),
E(NT,'Ephesians',6,12,'EPHES. VI, 12. pro subcœl. l. supracœl.','subcœlestibus','supracœlestibus'),
E(NT,'Ephesians',6,21,'21. post me dele omnia. & pone post faciam;','quæ ad me omnia (pertinent,) quid faciam,','quæ ad me (pertinent,) quid faciam omnia,',note='interpreted: "omnia" deleted after "me" and placed after "faciam"'),
E(NT,'Philippians',3,19,'PHILIPP. III, 19. & (quorum)','venter, (quorum) gloria','venter, & (quorum) gloria'),
E(NT,'1-Thessalonians',2,2,'1. THESSAL. II, 2. cum multo cert.','cum certamine','cum multo certamine'),
E(NT,'2-Thessalonians',3,6,'2. THESS. III, 6. lin. 2. del. &.','fratres, & in nomine','fratres, in nomine'),
E(NT,'1-Timothy',5,23,'1. TIMOTH. V, 23. stomachum tuum.','propter stomachum, &','propter stomachum tuum, &'),
E(NT,'Hebrews',4,6,'HEBR. IV, 6. quandoquidem itaque.','Quandoquidem relinquitur','Quandoquidem itaque relinquitur'),
E(NT,'Hebrews',9,19,'IX, 19. Pronuntiato.','Pronuntiato','Pronuntiato','already'),
E(NT,'Hebrews',13,20,'XIII, 20. ex mortuis.','reduxit mortuis','reduxit ex mortuis'),
E(NT,'James',5,14,'JAC. V, 14. ungunto.','& unguento illum','& ungunto illum'),
E(NT,'2-Peter',1,14,'2. PETR. I, 14. Dominus noster.','Dominus JESUS CHRISTUS','Dominus noster JESUS CHRISTUS'),
E(NT,'Revelation',14,18,'APOC. XIV, 18. botros vitis.','botros terræ','botros vitis'),
E(NT,'Revelation',19,18,'XIX, 18. pro carnem l. carnes.','& carnem omnium','& carnes omnium'),
E(NT,'Revelation',19,21,'21. sedentis','sedentes super equo','sedentis super equo'),
E(NT,'Revelation',20,2,'XX, 2. pro enim l. eum.','vinxitque eum','vinxitque eum','already'),
E(NT,'Revelation',21,3,'XXI, 3. verò Deus.','Ipse verò erit cum illis','Ipse verò DEUS erit cum illis',note='interpreted: "DEUS" (small caps) inserted after "verò"'),
]

def _verse_index(lines):
    """map (chapter, verse) -> list of line indices"""
    ch=0; last=None; idx={}
    for i,l in enumerate(lines):
        if l.startswith('<!--') or not l.strip(): continue
        m=CHH.match(l)
        if m: ch=BB.roman(m.group(1)); last=0; continue
        if l.startswith('#') or l.startswith('{'): continue
        m=VST.match(l)
        if m: last=int(m.group(1))
        elif last==0: last=1
        elif last is None: continue
        idx.setdefault((ch,last),[]).append(i)
    return idx

def apply_corrigenda(books):
    log=[]
    byname={(b['dir'],b['name']):b for b in books}
    for k,p in enumerate(P,1):
        rec=dict(p); rec['n']=k
        b=byname.get((p['dir'],p['book']))
        if b is None: rec['status']='FLAG not placed'; rec['why']='book not found'; log.append(rec); continue
        if p['kind']=='flag':
            rec['status']='FLAGGED (not applied)'; rec['why']=p['note']; log.append(rec); continue
        if p['kind']=='summary':
            hit=False
            for i,(n,s) in enumerate(b['sum']):
                if p['before'] in s and s.count(p['before'])==1:
                    rec['ctx_before']=s; b['sum'][i]=(n,s.replace(p['before'],p['after'])); rec['ctx_after']=b['sum'][i][1]; hit=True; break
            rec['status']='APPLIED (summary)' if hit else 'FLAGGED (no match in summary)'; rec['why']=p['note'] if hit else 'summary text not found'
            log.append(rec); continue
        idx=_verse_index(b['lines']).get((p['ch'],p['v']))
        if not idx: rec['status']='FLAGGED (verse not found)'; rec['why']=f"{p['book']} {p['ch']}:{p['v']} not found"; log.append(rec); continue
        txt='\n'.join(b['lines'][i] for i in idx)
        alts=p['before'] if isinstance(p['before'],list) else [p['before']]
        if p['kind']=='already':
            ok=any(a in txt for a in alts)
            rec['ctx_before']=txt; rec['ctx_after']=txt
            rec['status']='NO CHANGE (already reads so)' if ok else 'FLAGGED (reading not found)'
            rec['why']=p['note'] or 'the transcription already has the corrected reading (the page or the model reads it correctly); checked by string'
            log.append(rec); continue
        done=False
        for a in alts:
            if txt.count(a)==1:
                new=txt.replace(a,p['after']); done=True; break
        if not done:
            cnts=[txt.count(a) for a in alts]
            rec['ctx_before']=txt; rec['status']='FLAGGED (text does not match)'
            rec['why']=f"before-string not found exactly once (counts {cnts}); verse reads: {txt[:300]}"; log.append(rec); continue
        # keep the same number of lines: put the new text back in the first line, blank the rest if joined
        newlines=new.split('\n')
        if len(newlines)==len(idx):
            for i,l in zip(idx,newlines): b['lines'][i]=l
        else:
            b['lines'][idx[0]]=newlines[0] if len(newlines)==1 else newlines[0]
            for j,i in enumerate(idx[1:],1):
                b['lines'][i]=newlines[j] if j<len(newlines) else None
            b['lines']=[l for l in b['lines'] if l is not None]
        rec['ctx_before']=txt; rec['ctx_after']=new
        rec['status']='APPLIED' if 'APPLIED AT' not in p['note'] else 'APPLIED (different verse than cited)'
        rec['why']=p['note']; log.append(rec)
    return log

def write_log(log,path):
    from collections import Counter
    c=Counter(r['status'].split(' (')[0] if r['status'].startswith(('APPLIED','FLAGGED')) else r['status'] for r in log)
    out=['# Corrigenda applied (Schmidt 1708, phys 1763)','',
         'Generated by `scripts/build_all.py` (patch step in `scripts/corrigenda_patches.py`), so a rebuild re-applies every entry. Entries are the printed errata in `notes/corrigenda_entries.md`; each is applied at its verse, with before/after text below. Nothing here is pushed.','',
         f'Entries logged: {len(log)}. '+', '.join(f'{k}: {v}' for k,v in sorted(c.items())),'']
    for r in log:
        out.append(f"## {r['n']}. {r['book']} {r['ch']}:{r['v']}  [{r['status']}]" if r['kind']!='summary' else f"## {r['n']}. {r['book']} (chapter summary)  [{r['status']}]")
        out.append(f"- Errata: {r['entry']}")
        if r.get('why'): out.append(f"- Note: {r['why']}")
        if r.get('ctx_before') is not None:
            out.append(f"- Before: {r['ctx_before'][:700]}".replace('\n',' ⏎ '))
            out.append(f"- After:  {r['ctx_after'][:700]}".replace('\n',' ⏎ '))
        out.append('')
    open(path,'w').write('\n'.join(out))
