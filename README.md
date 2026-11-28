# durkit

Parse, convert, add, subtract and format human durations (`1h30m`, `2d 4h 500ms`), ISO 8601 durations (`P1DT2H30M`) and clock strings (`01:30:20.500`). Zero dependencies.

## Install

```bash
pip install .
```

Or run without installing:

```bash
python3 -m durkit --help
```

## Usage

### Parse and break down any duration

```bash
durkit parse "1h30m20s"
durkit parse "P2DT3H15M"
durkit parse "01:45:00.250" --json
```

### Convert to a target unit or format

```bash
durkit convert "2h30m" s
# 9000

durkit convert "9020s" iso
# PT2H30M20S

durkit convert "9020s" clock
# 02:30:20
```

### Duration arithmetic

```bash
durkit calc "1h30m + 45m - 15s"
# 2h 14m 45s
```

### Sum a list of durations (args or stdin)

```bash
printf "12m30s\n45m\n1h05m\n" | durkit sum
# 2h 2m 30s
```

## Run tests

```bash
python3 -m unittest discover -s tests
```

## License

MIT
