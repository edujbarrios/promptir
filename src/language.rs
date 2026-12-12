use regex::Regex;
use std::sync::LazyLock;

static WORD: LazyLock<Regex> = LazyLock::new(|| Regex::new(r"\p{L}+").unwrap());

fn typo(word: &str) -> Option<&'static str> {
    match word {
        "accoutn" => Some("account"),
        "adn" => Some("and"),
        "algoritm" => Some("algorithm"),
        "becuase" => Some("because"),
        "compliation" => Some("compilation"),
        "documetn" => Some("document"),
        "enviroment" => Some("environment"),
        "exmaple" => Some("example"),
        "fucntion" => Some("function"),
        "infomation" => Some("information"),
        "langauge" => Some("language"),
        "libary" => Some("library"),
        "mesage" => Some("message"),
        "neccessary" => Some("necessary"),
        "ouptut" => Some("output"),
        "paramter" => Some("parameter"),
        "promtp" => Some("prompt"),
        "pyhton" => Some("python"),
        "pytonh" => Some("python"),
        "recieve" => Some("receive"),
        "requrement" => Some("requirement"),
        "resouce" => Some("resource"),
        "soruce" => Some("source"),
        "strucutre" => Some("structure"),
        "teh" => Some("the"),
        "toknes" => Some("tokens"),
        "usre" => Some("user"),
        "writting" => Some("writing"),
        "apliacacion" => Some("aplicacion"),
        "archvio" => Some("archivo"),
        "compilacoin" => Some("compilacion"),
        "desarollo" => Some("desarrollo"),
        "documetno" => Some("documento"),
        "ejemlpo" => Some("ejemplo"),
        "escritrua" => Some("escritura"),
        "estrucutra" => Some("estructura"),
        "inforamcion" => Some("informacion"),
        "informacoin" => Some("informacion"),
        "instrucion" => Some("instruccion"),
        "lengauje" => Some("lenguaje"),
        "proeycto" => Some("proyecto"),
        "progrmacion" => Some("programacion"),
        "respuetsa" => Some("respuesta"),
        "usaurio" => Some("usuario"),
        _ => None,
    }
}

pub(crate) fn correct_typos(text: &str) -> String {
    WORD.replace_all(text, |caps: &regex::Captures<'_>| {
        let word = &caps[0];
        let lower = word.to_lowercase();
        let mut letters = word.chars();
        let title = letters.next().is_some_and(char::is_uppercase)
            && letters.all(char::is_lowercase);
        if word != lower && !title {
            return word.to_owned();
        }
        match typo(&lower) {
            Some(replacement) if title => {
                let mut chars = replacement.chars();
                let first = chars.next().unwrap();
                first.to_uppercase().collect::<String>() + chars.as_str()
            }
            Some(replacement) => replacement.to_owned(),
            None => word.to_owned(),
        }
    }).into_owned()
}

pub(crate) fn collapse_repeated(text: &str) -> String {
    let mut result = String::with_capacity(text.len());
    let mut end = 0;
    let mut previous = String::new();
    for word in WORD.find_iter(text) {
        let gap = &text[end..word.start()];
        let lower = word.as_str().to_lowercase();
        let repeatable = matches!(lower.as_str(),
            "the" | "and" | "of" | "to" | "el" | "la" | "los" | "las" | "de" | "del" | "que" | "y");
        if !(repeatable && previous == lower && !gap.is_empty()
            && gap.bytes().all(|b| b == b' ')) {
            result.push_str(gap);
            result.push_str(word.as_str());
        }
        previous = lower;
        end = word.end();
    }
    result.push_str(&text[end..]);
    result
}
