from __future__ import annotations

from dataclasses import dataclass

from .espn import Team


@dataclass(frozen=True)
class CountryDisplay:
    emoji: str
    japanese_name: str


COUNTRY_BY_ABBREVIATION: dict[str, CountryDisplay] = {
    "ALG": CountryDisplay("🇩🇿", "アルジェリア"),
    "ARG": CountryDisplay("🇦🇷", "アルゼンチン"),
    "AUS": CountryDisplay("🇦🇺", "オーストラリア"),
    "AUT": CountryDisplay("🇦🇹", "オーストリア"),
    "BEL": CountryDisplay("🇧🇪", "ベルギー"),
    "BIH": CountryDisplay("🇧🇦", "ボスニア・ヘルツェゴビナ"),
    "BRA": CountryDisplay("🇧🇷", "ブラジル"),
    "CAN": CountryDisplay("🇨🇦", "カナダ"),
    "CIV": CountryDisplay("🇨🇮", "コートジボワール"),
    "COD": CountryDisplay("🇨🇩", "コンゴ民主共和国"),
    "COL": CountryDisplay("🇨🇴", "コロンビア"),
    "CPV": CountryDisplay("🇨🇻", "カーボベルデ"),
    "CRO": CountryDisplay("🇭🇷", "クロアチア"),
    "CUW": CountryDisplay("🇨🇼", "キュラソー"),
    "CZE": CountryDisplay("🇨🇿", "チェコ"),
    "ECU": CountryDisplay("🇪🇨", "エクアドル"),
    "EGY": CountryDisplay("🇪🇬", "エジプト"),
    "ENG": CountryDisplay("🏴󠁧󠁢󠁥󠁮󠁧󠁿", "イングランド"),
    "ESP": CountryDisplay("🇪🇸", "スペイン"),
    "FRA": CountryDisplay("🇫🇷", "フランス"),
    "GER": CountryDisplay("🇩🇪", "ドイツ"),
    "GHA": CountryDisplay("🇬🇭", "ガーナ"),
    "HAI": CountryDisplay("🇭🇹", "ハイチ"),
    "IRN": CountryDisplay("🇮🇷", "イラン"),
    "IRQ": CountryDisplay("🇮🇶", "イラク"),
    "JOR": CountryDisplay("🇯🇴", "ヨルダン"),
    "JPN": CountryDisplay("🇯🇵", "日本"),
    "KOR": CountryDisplay("🇰🇷", "韓国"),
    "KSA": CountryDisplay("🇸🇦", "サウジアラビア"),
    "MAR": CountryDisplay("🇲🇦", "モロッコ"),
    "MEX": CountryDisplay("🇲🇽", "メキシコ"),
    "NED": CountryDisplay("🇳🇱", "オランダ"),
    "NOR": CountryDisplay("🇳🇴", "ノルウェー"),
    "NZL": CountryDisplay("🇳🇿", "ニュージーランド"),
    "PAN": CountryDisplay("🇵🇦", "パナマ"),
    "PAR": CountryDisplay("🇵🇾", "パラグアイ"),
    "POR": CountryDisplay("🇵🇹", "ポルトガル"),
    "QAT": CountryDisplay("🇶🇦", "カタール"),
    "RSA": CountryDisplay("🇿🇦", "南アフリカ"),
    "SCO": CountryDisplay("🏴󠁧󠁢󠁳󠁣󠁴󠁿", "スコットランド"),
    "SEN": CountryDisplay("🇸🇳", "セネガル"),
    "SUI": CountryDisplay("🇨🇭", "スイス"),
    "SWE": CountryDisplay("🇸🇪", "スウェーデン"),
    "TUN": CountryDisplay("🇹🇳", "チュニジア"),
    "TUR": CountryDisplay("🇹🇷", "トルコ"),
    "URU": CountryDisplay("🇺🇾", "ウルグアイ"),
    "USA": CountryDisplay("🇺🇸", "アメリカ"),
    "UZB": CountryDisplay("🇺🇿", "ウズベキスタン"),
}

COUNTRY_BY_ENGLISH_NAME: dict[str, CountryDisplay] = {
    "australia": COUNTRY_BY_ABBREVIATION["AUS"],
    "argentina": COUNTRY_BY_ABBREVIATION["ARG"],
    "algeria": COUNTRY_BY_ABBREVIATION["ALG"],
    "austria": COUNTRY_BY_ABBREVIATION["AUT"],
    "belgium": COUNTRY_BY_ABBREVIATION["BEL"],
    "bosnia-herzegovina": COUNTRY_BY_ABBREVIATION["BIH"],
    "brazil": COUNTRY_BY_ABBREVIATION["BRA"],
    "canada": COUNTRY_BY_ABBREVIATION["CAN"],
    "cape verde": COUNTRY_BY_ABBREVIATION["CPV"],
    "colombia": COUNTRY_BY_ABBREVIATION["COL"],
    "congo dr": COUNTRY_BY_ABBREVIATION["COD"],
    "croatia": COUNTRY_BY_ABBREVIATION["CRO"],
    "curaçao": COUNTRY_BY_ABBREVIATION["CUW"],
    "czechia": COUNTRY_BY_ABBREVIATION["CZE"],
    "ecuador": COUNTRY_BY_ABBREVIATION["ECU"],
    "egypt": COUNTRY_BY_ABBREVIATION["EGY"],
    "england": COUNTRY_BY_ABBREVIATION["ENG"],
    "france": COUNTRY_BY_ABBREVIATION["FRA"],
    "germany": COUNTRY_BY_ABBREVIATION["GER"],
    "ghana": COUNTRY_BY_ABBREVIATION["GHA"],
    "haiti": COUNTRY_BY_ABBREVIATION["HAI"],
    "iran": COUNTRY_BY_ABBREVIATION["IRN"],
    "iraq": COUNTRY_BY_ABBREVIATION["IRQ"],
    "ivory coast": COUNTRY_BY_ABBREVIATION["CIV"],
    "japan": COUNTRY_BY_ABBREVIATION["JPN"],
    "jordan": COUNTRY_BY_ABBREVIATION["JOR"],
    "mexico": COUNTRY_BY_ABBREVIATION["MEX"],
    "morocco": COUNTRY_BY_ABBREVIATION["MAR"],
    "netherlands": COUNTRY_BY_ABBREVIATION["NED"],
    "new zealand": COUNTRY_BY_ABBREVIATION["NZL"],
    "norway": COUNTRY_BY_ABBREVIATION["NOR"],
    "panama": COUNTRY_BY_ABBREVIATION["PAN"],
    "paraguay": COUNTRY_BY_ABBREVIATION["PAR"],
    "portugal": COUNTRY_BY_ABBREVIATION["POR"],
    "qatar": COUNTRY_BY_ABBREVIATION["QAT"],
    "saudi arabia": COUNTRY_BY_ABBREVIATION["KSA"],
    "scotland": COUNTRY_BY_ABBREVIATION["SCO"],
    "senegal": COUNTRY_BY_ABBREVIATION["SEN"],
    "south africa": COUNTRY_BY_ABBREVIATION["RSA"],
    "south korea": COUNTRY_BY_ABBREVIATION["KOR"],
    "spain": COUNTRY_BY_ABBREVIATION["ESP"],
    "sweden": COUNTRY_BY_ABBREVIATION["SWE"],
    "switzerland": COUNTRY_BY_ABBREVIATION["SUI"],
    "tunisia": COUNTRY_BY_ABBREVIATION["TUN"],
    "türkiye": COUNTRY_BY_ABBREVIATION["TUR"],
    "united states": COUNTRY_BY_ABBREVIATION["USA"],
    "uruguay": COUNTRY_BY_ABBREVIATION["URU"],
    "uzbekistan": COUNTRY_BY_ABBREVIATION["UZB"],
}


def localized_team_name(team: Team) -> str:
    country_display = COUNTRY_BY_ABBREVIATION.get(team.abbreviation.upper())
    if country_display is None:
        country_display = COUNTRY_BY_ENGLISH_NAME.get(team.display_name.casefold())
    return _format_country_display(country_display, fallback_name=team.display_name)


def localized_country_name(english_name: str) -> str:
    country_display = COUNTRY_BY_ENGLISH_NAME.get(english_name.casefold())
    return _format_country_display(country_display, fallback_name=english_name)


def localized_group_name(group_name: str) -> str:
    if group_name.startswith("Group "):
        return "グループ" + group_name.removeprefix("Group ")
    return group_name


def _format_country_display(country_display: CountryDisplay | None, fallback_name: str) -> str:
    if country_display is None:
        return fallback_name
    return f"{country_display.emoji} {country_display.japanese_name}"
