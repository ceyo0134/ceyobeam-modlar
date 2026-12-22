"""Mod adi, takma ad ve aciklama denetimi."""
import re
TR = str.maketrans('ıİIşŞçÇğĞüÜöÖâîû@$013457!', 'iiissccgguuooaiuasoieastı'.replace('ı', 'i'))
TAM = set('amk aq amq mk sik siki sikis gote ibne amina anan ananin anani dick cock cunt fag nazi hitler porn porno sex seks'.split())
ICINDE = 'orospu siktir sikeyim sikerim sikik yarrak yarak gavat kahpe pezevenk amcik ananisik anasini gotveren kaltak fuck nigger nigga bitch whore asshole faggot rape'.split()


def sade(s): return re.sub(r'[^a-z ]+', ' ', re.sub(r'[̀-ͯ]', '', s).translate(TR).lower())


def kufur(*yazi):
    for y in yazi:
        if re.search(r'\b(göt|piç|oç)\b', (y or '').lower()): return True
        s = sade(y or ''); k = s.split(); b = re.sub(r'(.)\1{2,}', r'\1', s.replace(' ', ''))
        if any(x in TAM for x in k) or any(x in b for x in ICINDE): return True
    return False


def ad_gecerli(s): return bool(re.fullmatch(r'[\w \-()]{2,24}', s or '')) and s == s.strip() and re.search(r'\w', s) is not None


def kimlik(s):
    k = re.sub(r'[^a-z0-9]+', '-', (s or '').translate(str.maketrans('ıİIşŞçÇğĞüÜöÖâîû', 'iiissccgguuooaiu')).lower()).strip('-')
    return k[:32] or 'mod'
