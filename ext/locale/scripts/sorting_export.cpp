// ext/locale/scripts/sorting_export.cpp
// Writes what ICU knows about sorting: the elements
// of each character, for the root order and for each
// locale named on the command line. ICU builds them
// from the rules of CLDR. sorting_tables.py reads the
// output. With `-cases <n>` before the locales it
// writes n sorted texts for each locale and option
// instead, for check_sorting.sndl. It uses inner
// headers of ICU, so it is built against ICU's own
// source: make-tables.sh.
#define private public
#define protected public
#include "unicode/tblcoll.h"
#undef private
#undef protected
#include "unicode/normalizer2.h"
#include "unicode/uchar.h"
#include "unicode/uniset.h"
#include "unicode/usetiter.h"
#include "collationdata.h"
#include "collationroot.h"
#include "collationsettings.h"
#include "ucol_imp.h"
#include "uresimp.h"
#include "collationsets.h"
#include "utf16collationiterator.h"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <set>
#include <string>
#include <vector>

using namespace icu;

static const Normalizer2 *nfd;
static UErrorCode status = U_ZERO_ERROR;

static void check(const char *what) {
    if (U_FAILURE(status)) {
        fprintf(stderr, "%s: %s\n", what, u_errorName(status));
        exit(1);
    }
}

typedef std::vector<int64_t> Elements;

static Elements elementsOf(const CollationData *d, const UnicodeString &s) {
    UTF16CollationIterator it(d, false, s.getBuffer(), s.getBuffer(),
                              s.getBuffer() + s.length());
    Elements out;
    for (;;) {
        int64_t ce = it.nextCE(status);
        check("nextCE");
        if (ce == Collation::NO_CE) break;
        out.push_back(ce);
    }
    return out;
}

// primary.secondary.case.tertiary, with nothing for
// an element that is ignored as a whole
static void print(char kind, const UnicodeString &s, const Elements &ces) {
    printf("%c", kind);
    for (int32_t i = 0; i < s.length(); i = s.moveIndex32(i, 1))
        printf(" %X", s.char32At(i));
    printf(" ;");
    for (int64_t ce : ces) {
        uint32_t low = (uint32_t)ce;
        if ((ce >> 32) == 0 && (low & 0xffff3f3f) == 0) continue;
        printf(" %X.%X.%X.%X", (uint32_t)(ce >> 32), low >> 16,
               (low >> 14) & 3, low & 0x3f3f);
    }
    printf("\n");
}

static bool isHan(UChar32 c) {
    return u_hasBinaryProperty(c, UCHAR_UNIFIED_IDEOGRAPH);
}

static void strings(const UnicodeSet &set, char kind, const CollationData *d,
                    std::set<std::string> &done) {
    UnicodeSetIterator it(set);
    while (it.next()) {
        UnicodeString s = nfd->normalize(it.getString(), status);
        std::string key;
        s.toUTF8String(key);
        if (s.isEmpty() || !done.insert(key).second) continue;
        print(kind, s, elementsOf(d, s));
    }
}

// Builds the order of a locale from its rules. The one
// that is ready in ICU's data stands on the other root
// order, and is refused. Without rules it is the root.
static const RuleBasedCollator *open(const char *name) {
    Locale locale = Locale::forLanguageTag(name, status);
    LocalUResourceBundlePointer bundle(
        ures_open(U_ICUDATA_COLL, locale.getName(), &status));
    LocalUResourceBundlePointer all(
        ures_getByKeyWithFallback(bundle.getAlias(), "collations", nullptr, &status));
    check(name);
    UErrorCode none = U_ZERO_ERROR;
    int32_t length = 0;
    const char16_t *kind = ures_getStringByKeyWithFallback(
        all.getAlias(), "default", &length, &none);
    char type[64] = "standard";
    if (U_SUCCESS(none)) u_UCharsToChars(kind, type, length + 1);
    none = U_ZERO_ERROR;
    UnicodeString rules;
    CollationLoader::loadRules(locale.getName(), type, rules, none);
    if (U_FAILURE(none)) rules.remove();
    const RuleBasedCollator *c = new RuleBasedCollator(rules, status);
    check(name);
    return c;
}

// Texts at random from what a locale sorts in a way of
// its own and from common letters, in ICU's order:
// `=` or `<` and the code points. A line `L` names the
// locale and the options.
static void cases(const char *tag, int count) {
    static const char *names[] = {"", " numeric", " case", " accents",
                                  " case accents", " signs"};
    static uint64_t seed = 88172645463325252ull;
    auto next = [&](int n) {
        seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17;
        return (int)(seed % (uint64_t)n);
    };
    const RuleBasedCollator *c = open(tag);
    std::vector<UnicodeString> parts;
    LocalPointer<UnicodeSet> tailored(c->getTailoredSet(status));
    check("tailored");
    UnicodeSetIterator it(*tailored);
    while (it.next())
        // but for ICU's marks of the start of a script
        if (it.getString().charAt(0) != 0xfdd0 && it.getString().charAt(0) != 0xfdd1)
            parts.push_back(it.getString());
    // the scripts of the languages with an order
    UnicodeSet letters(UnicodeString(u"[[:L:][:M:][:Nd:][:P:][:S:]&"
        u"[[:Latn:][:Grek:][:Cyrl:][:Arab:][:Hebr:][:Deva:][:Thai:]"
        u"[:Hang:][:Hira:][:Kana:][:Hani:][:Beng:][:Taml:][:Geor:]"
        u"[:Armn:][:Zinh:][:Zyyy:]]]"), status);
    check("letters");
    UnicodeString common(u"aAbBcCdDeEfghijklmnoOpqrsStTuUvwxyYzZ019 -.\u0301\u0308\u030a");
    for (int option = 0; option < 6; option++) {
        LocalPointer<Collator> own(c->clone());
        if (option == 1) own->setAttribute(UCOL_NUMERIC_COLLATION, UCOL_ON, status);
        if (option == 2) own->setStrength(Collator::SECONDARY);
        if (option == 3 || option == 4) own->setStrength(Collator::PRIMARY);
        if (option == 3) own->setAttribute(UCOL_CASE_LEVEL, UCOL_ON, status);
        if (option == 5) own->setAttribute(UCOL_ALTERNATE_HANDLING, UCOL_SHIFTED, status);
        // the package always takes a text apart
        own->setAttribute(UCOL_NORMALIZATION_MODE, UCOL_ON, status);
        check("options");
        // by sort key: compare() skips what two texts
        // start with alike, and then keeps a mark that
        // stands on punctuation left out
        std::vector<std::pair<std::string, UnicodeString>> texts;
        UnicodeString stem;
        for (int i = 0; i < count; i++) {
            // texts in groups that start alike
            if (i % 4 == 0) stem.remove();
            UnicodeString s(stem);
            for (int k = 1 + next(4); k > 0; k--) {
                int kind = next(10);
                if (kind < 4 && !parts.empty()) s.append(parts[next((int)parts.size())]);
                else if (kind < 9) s.append(common.charAt(next(common.length())));
                else s.append(letters.charAt(next(letters.size())));
            }
            if (i % 4 == 0) stem = s;
            uint8_t buffer[1000];
            int size = own->getSortKey(s, buffer, sizeof buffer);
            texts.push_back({std::string((char *)buffer, size), s});
        }
        std::stable_sort(texts.begin(), texts.end(),
            [](const auto &a, const auto &b) { return a.first < b.first; });
        printf("L %s%s\n", tag, names[option]);
        for (size_t i = 0; i < texts.size(); i++) {
            const UnicodeString &s = texts[i].second;
            printf("%c", i > 0 && texts[i].first == texts[i - 1].first ? '=' : '<');
            for (int32_t j = 0; j < s.length(); j = s.moveIndex32(j, 1))
                printf(" %X", s.char32At(j));
            printf("\n");
        }
    }
}

int main(int argc, char **argv) {
    nfd = Normalizer2::getNFDInstance(status);
    // the root order with Han by code point, a third
    // of the size of the one by radical and stroke
    CollationRoot::forceLoadFromFile(argv[1], status);
    check(argv[1]);
    if (argc > 3 && std::string(argv[2]) == "-cases") {
        for (int i = 4; i < argc; i++) cases(argv[i], atoi(argv[3]));
        return 0;
    }
    const RuleBasedCollator *root = open("und");
    const CollationData *d = root->data;
    std::set<std::string> done;
    std::set<uint32_t> primaries;
    uint32_t before = 0;
    // Han in its two blocks: the primaries go up
    // with the code points, first the core ones
    for (int pass = 0; pass < 2; pass++)
        for (UChar32 c = 0; c <= 0x10ffff; c++) {
            bool core = (c >= 0x4e00 && c <= 0x9fff) || (c >= 0xf900 && c <= 0xfaff);
            if (!isHan(c) || core != (pass == 0)) continue;
            Elements e = elementsOf(d, UnicodeString(c));
            uint32_t p = (uint32_t)(e[0] >> 32);
            if (e.size() != 1 || p <= before) {
                fprintf(stderr, "Han out of order: %X\n", c);
                return 1;
            }
            if (before == 0) printf("H %X\n", p);
            before = p;
            printf("P %X %X\n", c, p);
        }
    printf("h %X\n", before);
    // the marks, with their combining classes
    for (UChar32 c = 0, from = 0; c <= 0x10ffff; c++) {
        int now = u_getCombiningClass(c);
        if (c < 0x10ffff && u_getCombiningClass(c + 1) == now) continue;
        if (now != 0) printf("M %X %X %X\n", from, c, now);
        from = c + 1;
    }
    for (UChar32 c = 0, from = -1; c <= 0x110000; c++) {
        bool now = c <= 0x10ffff && isHan(c);
        if (now && from < 0) from = c;
        if (!now && from >= 0) {
            printf("U %X %X\n", from, c - 1);
            from = -1;
        }
    }
    for (UChar32 c = 0; c <= 0x10ffff; c++) {
        if (U_IS_SURROGATE(c) || isHan(c) || (c >= 0xac00 && c <= 0xd7a3)) continue;
        if (Collation::hasCE32Tag(d->getCE32(c), Collation::IMPLICIT_TAG)) continue;
        UnicodeString s(c), n = nfd->normalize(s, status);
        // the text is always taken apart first
        Elements e = elementsOf(d, n);
        for (int64_t ce : e) primaries.insert((uint32_t)(ce >> 32));
        if (n != s) {
            continue;
        }
        print('R', s, e);
        done.insert(s.toUTF8String(*new std::string));
    }
    UnicodeSet contractions;
    root->internalGetContractionsAndExpansions(&contractions, nullptr, true, status);
    strings(contractions, 'R', d, done);

    for (int i = 2; i < argc; i++) {
        const RuleBasedCollator *c = open(argv[i]);
        const CollationSettings *s = c->settings;
        printf("L %s strength=%d shifted=%d top=%X case=%d back=%d\n", argv[i],
               (int)s->getStrength(), s->getAlternateHandling() == UCOL_SHIFTED,
               s->variableTop, (int)s->getCaseFirst(), (int)s->hasBackwardSecondary());
        if (s->hasReordering())
            for (uint32_t p : primaries)
                if (p != 0) printf("O %X %X\n", p, s->reorder(p));
        if (s->hasReordering()) printf("O %X %X\n", before, s->reorder(before));
        if (c->data == d) continue;
        std::set<std::string> seen;
        LocalPointer<UnicodeSet> tailored(c->getTailoredSet(status));
        strings(*tailored, 'T', c->data, seen);
        UnicodeSet more;
        c->internalGetContractionsAndExpansions(&more, nullptr, true, status);
        check("contractions");
        strings(more, 'T', c->data, seen);
        // where the primaries of the locale itself go
        if (!s->hasReordering()) continue;
        std::set<uint32_t> own;
        for (const std::string &text : seen)
            for (int64_t ce : elementsOf(c->data, UnicodeString::fromUTF8(text)))
                if (!primaries.count((uint32_t)(ce >> 32)))
                    own.insert((uint32_t)(ce >> 32));
        for (uint32_t p : own) printf("o %X %X\n", p, s->reorder(p));
    }
    return 0;
}
