# bash completion for fang 0.2.0
# Flags are taken from the fang 0.2.0 argument parser.

_fang() {
    local cur prev opts
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"
    opts="-e --regexp -f --file -F --fixed-strings --no-fixed-strings -i --ignore-case -s --case-sensitive -S --smart-case -w --word-regexp -x --line-regexp --unicode --no-unicode -P --pcre2 --no-pcre2 --engine --auto-hybrid-regex --no-auto-hybrid-regex --pcre2-unicode --no-pcre2-unicode --pcre2-version -U --multiline --multiline-dotall --no-multiline -E --encoding -g --glob --iglob -t --type -T --type-not --type-add --type-list --no-ignore -. --hidden --no-hidden -z --search-zip --no-search-zip -a --text --no-text --binary --no-binary -u --unrestricted -L --follow --no-follow -d --max-depth -c --count --count-matches -l --files-with-matches --files-without-match --files -v --invert-match -o --only-matching -n --line-number -N --no-line-number --column -b --byte-offset -H --with-filename -I --no-filename -A --after-context -B --before-context -C --context -m --max-count -r --replace --vimgrep --json --color --heading --no-heading -0 --null -q --quiet --stats -M --max-columns --max-columns-preview --sort --sortr -j --threads --no-config --no-mmap --no-messages -V --version -h --help"

    case "$prev" in
        -t|--type|-T|--type-not)
            COMPREPLY=( $(compgen -W "c cpp css csv docker elisp go graphql haskell html java js json kotlin log lua make md nix ocaml php proto py rattle ruby rust scala sh sql swift tf toml ts txt vim xml yaml zig" -- "$cur") )
            return 0
            ;;
        --engine)
            COMPREPLY=( $(compgen -W "default pcre2 auto" -- "$cur") )
            return 0
            ;;
        --color)
            COMPREPLY=( $(compgen -W "auto always never" -- "$cur") )
            return 0
            ;;
        --sort|--sortr)
            COMPREPLY=( $(compgen -W "none path modified accessed created" -- "$cur") )
            return 0
            ;;
        -E|--encoding)
            COMPREPLY=( $(compgen -W "none auto utf-8" -- "$cur") )
            return 0
            ;;
        -f|--file)
            COMPREPLY=( $(compgen -f -- "$cur") )
            return 0
            ;;
        -d|--max-depth|-A|--after-context|-B|--before-context|-C|--context|-m|--max-count|-M|--max-columns|-j|--threads)
            return 0
            ;;
        -e|--regexp|-g|--glob|--iglob|--type-add|-r|--replace)
            return 0
            ;;
    esac

    case "$cur" in
        --*=*)
            local opt="${cur%%=*}" val="${cur#*=}"
            case "$opt" in
                --type|--type-not)
                    COMPREPLY=( $(compgen -W "c cpp css csv docker elisp go graphql haskell html java js json kotlin log lua make md nix ocaml php proto py rattle ruby rust scala sh sql swift tf toml ts txt vim xml yaml zig" -P "${opt}=" -- "$val") ) ;;
                --engine)
                    COMPREPLY=( $(compgen -W "default pcre2 auto" -P "${opt}=" -- "$val") ) ;;
                --color)
                    COMPREPLY=( $(compgen -W "auto always never" -P "${opt}=" -- "$val") ) ;;
                --sort|--sortr)
                    COMPREPLY=( $(compgen -W "none path modified accessed created" -P "${opt}=" -- "$val") ) ;;
                --encoding)
                    COMPREPLY=( $(compgen -W "none auto utf-8" -P "${opt}=" -- "$val") ) ;;
                --file)
                    COMPREPLY=( $(compgen -f -P "${opt}=" -- "$val") ) ;;
            esac
            return 0
            ;;
        -*)
            COMPREPLY=( $(compgen -W "$opts" -- "$cur") )
            return 0
            ;;
    esac

    COMPREPLY=( $(compgen -f -- "$cur") )
    return 0
}

complete -o filenames -F _fang fang fg
