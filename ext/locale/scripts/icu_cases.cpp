// ext/locale/scripts/icu_cases.cpp
// Writes what ICU makes of many values in many
// locales, for check_locale.sndl to compare with.
//   icu_cases <file with tags, one a line>
// A line has a kind, a tag, the values and ICU's
// text, with tabs between.
#include <cstdio>
#include <fstream>
#include <string>
#include <vector>
#include <unicode/datefmt.h>
#include <unicode/smpdtfmt.h>
#include <unicode/listformatter.h>
#include <unicode/numberformatter.h>
#include <unicode/plurrule.h>
#include <unicode/reldatefmt.h>
#include <unicode/ustring.h>
#include <unicode/locdspnm.h>
#include <unicode/timezone.h>
#include <unicode/tznames.h>
#include <unicode/ucal.h>
#include <unicode/uniset.h>

using namespace icu;
using namespace icu::number;

static UErrorCode status = U_ZERO_ERROR;

static void line(const char *kind, const std::string &tag,
                 const std::string &value, const UnicodeString &text) {
    if (U_FAILURE(status)) {
        fprintf(stderr, "%s %s %s: %s\n", kind, tag.c_str(), value.c_str(),
                u_errorName(status));
        status = U_ZERO_ERROR;
        return;
    }
    std::string s;
    text.toUTF8String(s);
    printf("%s\t%s\t%s\t%s\n", kind, tag.c_str(), value.c_str(), s.c_str());
}

static UnicodeString say(const RelativeDateTimeFormatter &r, bool words,
                         double n, URelativeDateTimeUnit unit) {
    UnicodeString out;
    if (words) r.format(n, unit, out, status);
    else r.formatNumeric(n, unit, out, status);
    return out;
}

// Upper and lower case: each character that has one,
// and texts at random.
static void cases() {
    static const char16_t common[] = u"iIjJ\u0130\u0131\u012e\u012f\u00cc\u00cd\u0128aAzZ "
        u"\u0307\u0300\u0301\u0303\u0328\u0323\u0308\u0345\u0342\u0313"
        u"\u03a3\u03c3\u03c2'.-\u00df\u0587\u0149\ufb03";
    UnicodeSet greek(UnicodeString(u"[[:Greek:][\\u0300\\u0301\\u0308\\u0342\\u0345]]"), status);
    UnicodeSet cased(UnicodeString(u"[:Cased:]"), status);
    unsigned seed = 1;
    auto next = [&](int n) {
        seed = seed * 1103515245u + 12345u;
        return (int)((seed >> 16) % (unsigned)n);
    };
    for (const char *tag : {"en", "tr", "az", "lt", "el", "hy", "de"}) {
        Locale l(tag);
        auto both = [&](const UnicodeString &s) {
            std::string value;
            s.toUTF8String(value);
            line("upper", tag, value, UnicodeString(s).toUpper(l));
            line("lower", tag, value, UnicodeString(s).toLower(l));
        };
        for (int i = 0; i < cased.size(); i++) both(UnicodeString(cased.charAt(i)));
        bool mostly = std::string(tag) == "el";
        for (int i = 0; i < 4000; i++) {
            UnicodeString s;
            for (int k = 1 + next(7); k > 0; k--)
                if (next(10) < (mostly ? 7 : 2)) s.append(greek.charAt(next(greek.size())));
                else s.append(common[next(sizeof common / 2 - 1)]);
            both(s);
        }
    }
}

int main(int, char **argv) {
    std::ifstream in(argv[1]);
    std::vector<std::string> tags;
    for (std::string t; std::getline(in, t);) tags.push_back(t);
    const char *values[] = {"0", "1", "-1", "12", "999", "1000", "-1234", "9999",
        "10000", "12345", "123456", "1234567.891", "0.5", "0.0005", "0.0015",
        "2.5", "3.5", "1.0", "99.995", "1000000000000000", "0.07"};
    const char *amounts[] = {"0", "1", "-5", "12490", "1234567.895", "-0.5"};
    const char *currencies[] = {"EUR", "USD", "JPY", "HUF", "CHF", "INR", "KWD",
        "GBP", "XYZ"};
    const char *shorts[] = {"0", "0.012", "0.55", "1", "1.25", "15.5", "999",
        "1000", "1234", "-1500", "2000", "12345", "99999", "123456", "999999",
        "1000000", "1200000", "2000000", "5000000", "25000000", "350000000",
        "1000000000", "7654321000", "1000000000000", "123456789012345",
        "9876543210987654"};
    const int days[] = {-3, -2, -1, 0, 1, 2, 3, 5, 11, 21, 100};
    const std::pair<const char *, URelativeDateTimeUnit> units[] = {
        {"Second", UDAT_REL_UNIT_SECOND}, {"Minute", UDAT_REL_UNIT_MINUTE},
        {"Hour", UDAT_REL_UNIT_HOUR}, {"Day", UDAT_REL_UNIT_DAY},
        {"Week", UDAT_REL_UNIT_WEEK}, {"Month", UDAT_REL_UNIT_MONTH},
        {"Quarter", UDAT_REL_UNIT_QUARTER}, {"Year", UDAT_REL_UNIT_YEAR}};
    const std::pair<const char *, double> dates[] = {
        {"2026-12-24T14:30:05", 1798122605e3}, {"2001-02-03T00:07:09", 981158829e3},
        {"1999-08-31T12:00:00", 936100800e3}, {"2024-05-01T05:59:59", 1714543199e3}};
    const DateFormat::EStyle styles[] = {DateFormat::kFull, DateFormat::kLong,
        DateFormat::kMedium, DateFormat::kShort};
    const char *lengths[] = {"Full", "Long", "Medium", "Short"};
    for (const std::string &tag : tags) {
        Locale l = Locale::forLanguageTag(tag, status);
        // other calendars are not in the package
        l.setKeywordValue("calendar", "gregorian", status);
        auto base = NumberFormatter::withLocale(l);
        for (const char *v : values) {
            auto f = base.precision(Precision::maxFraction(3));
            line("number", tag, v, f.formatDecimal(v, status).toString(status));
            auto p = base.unit(MeasureUnit::getPercent())
                .scale(Scale::powerOfTen(2)).precision(Precision::integer());
            line("percent", tag, v, p.formatDecimal(v, status).toString(status));
        }
        for (const char *c : currencies) {
            CurrencyUnit unit(StringPiece(c), status);
            for (const char *v : amounts) {
                std::string value = std::string(c) + " " + v;
                auto f = base.unit(unit);
                line("money", tag, value, f.formatDecimal(v, status).toString(status));
                line("narrow", tag, value,
                     f.unitWidth(UNUM_UNIT_WIDTH_NARROW).formatDecimal(v, status)
                         .toString(status));
                line("code", tag, value,
                     f.unitWidth(UNUM_UNIT_WIDTH_ISO_CODE).formatDecimal(v, status)
                         .toString(status));
                line("account", tag, value,
                     f.sign(UNUM_SIGN_ACCOUNTING).formatDecimal(v, status)
                         .toString(status));
            }
        }
        for (const char *v : shorts) {
            line("short", tag, v, base.notation(Notation::compactShort())
                 .formatDecimal(v, status).toString(status));
            line("long", tag, v, base.notation(Notation::compactLong())
                 .formatDecimal(v, status).toString(status));
        }
        LocalPointer<PluralRules> one(PluralRules::forLocale(l, status));
        LocalPointer<PluralRules> nth(PluralRules::forLocale(l, UPLURAL_TYPE_ORDINAL, status));
        for (int n : {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 20, 21, 22, 23,
                      25, 40, 42, 60, 70, 71, 80, 81, 100, 101, 102, 103, 104, 111, 112,
                      200, 221, 800, 1000, 1001, 1002, 100000, 1000000, 2000000}) {
            line("plural", tag, std::to_string(n), one->select(n));
            line("ordinal", tag, std::to_string(n), nth->select(n));
        }
        for (const char *v : {"0.0", "1.0", "0.5", "1.5", "1.1", "2.10", "0.02", "5.3"}) {
            auto q = base.precision(Precision::fixedFraction(
                (int)std::string(v).size() - 2)).formatDecimal(v, status);
            line("plural", tag, v, one->select(q, status));
        }
        for (auto &d : dates)
            for (int i = 0; i < 4; i++) {
                LocalPointer<DateFormat> f(DateFormat::createDateInstance(styles[i], l));
                f->setTimeZone(*TimeZone::getGMT());
                UnicodeString out;
                std::string value = std::string(lengths[i]) + " " + d.first;
                line("date", tag, value, f->format(d.second, out));
                // with a zone at an offset, for full and long
                LocalPointer<DateFormat> t(DateFormat::createTimeInstance(styles[i], l));
                LocalPointer<TimeZone> z(TimeZone::createTimeZone(
                    i < 2 ? "GMT+05:30" : "GMT"));
                t->setTimeZone(*z);
                out.remove();
                double at = i < 2 ? d.second - 5.5 * 3600e3 : d.second;
                line("time", tag, value, t->format(at, out));
                LocalPointer<DateFormat> b(DateFormat::createDateTimeInstance(
                    styles[i], styles[i < 2 ? 3 : i], l));
                b->setTimeZone(*TimeZone::getGMT());
                out.remove();
                line("both", tag, value, b->format(d.second, out));
            }
        RelativeDateTimeFormatter r(l, status);
        for (auto &u : units)
            for (int n : days) {
                std::string value = std::string(u.first) + " " + std::to_string(n);
                line("relative", tag, value, say(r, true, n, u.second));
                line("away", tag, value, say(r, false, n, u.second));
            }
        const std::pair<const char *, UListFormatterType> kinds[] = {
            {"And", ULISTFMT_TYPE_AND}, {"Or", ULISTFMT_TYPE_OR},
            {"Units", ULISTFMT_TYPE_UNITS}};
        UnicodeString items[] = {u"A", u"B", u"C", u"D"};
        for (auto &k : kinds) {
            LocalPointer<ListFormatter> f(ListFormatter::createInstance(
                l, k.second, ULISTFMT_WIDTH_WIDE, status));
            for (int n = 0; n <= 4; n++) {
                UnicodeString out;
                line("list", tag, std::string(k.first) + " " + std::to_string(n),
                     f->format(items, n, out, status));
            }
        }
        LocalPointer<LocaleDisplayNames> names(LocaleDisplayNames::createInstance(l, ULDN_DIALECT_NAMES));
        for (const char *c : {"en", "hu", "de", "zh", "ar", "xh", "zxx", "en-GB",
                              "zh-Hant", "sr-Latn-RS", "pt-BR", "eo", "hu-HU"}) {
            UnicodeString out;
            line("language", tag, c, names->localeDisplayName(
                Locale::forLanguageTag(c, status), out));
        }
        for (const char *c : {"HU", "US", "GB", "CN", "001", "419", "XK", "AQ"}) {
            UnicodeString out;
            line("region", tag, c, names->regionDisplayName(c, out));
        }
        LocalPointer<TimeZoneNames> zones(TimeZoneNames::createInstance(l, status));
        for (const char *z : {"Europe/Budapest", "Europe/London", "America/New_York",
                              "Asia/Kolkata", "Asia/Tokyo", "Etc/UTC", "Asia/Tashkent",
                              "Europe/Istanbul", "Pacific/Honolulu"}) {
            // the zone that CLDR has names for
            UnicodeString id, own(z);
            UChar known[100];
            int32_t size = ucal_getCanonicalTimeZoneID(own.getBuffer(), own.length(),
                known, 100, nullptr, &status);
            id.setTo(known, size);
            for (auto &k : {std::make_pair("AllYear", UTZNM_LONG_GENERIC),
                            std::make_pair("Winter", UTZNM_LONG_STANDARD),
                            std::make_pair("Summer", UTZNM_LONG_DAYLIGHT)}) {
                UnicodeString out;
                zones->getDisplayName(id, k.second, dates[0].second, out);
                // the package makes one where ICU has none
                if (!out.isBogus() && !out.isEmpty())
                    line("zone", tag, std::string(k.first) + " " + z, out);
            }
            UnicodeString city;
            zones->getExemplarLocationName(id, city);
            if (!city.isBogus()) line("city", tag, z, city);
        }
    }
    cases();
    return 0;
}
