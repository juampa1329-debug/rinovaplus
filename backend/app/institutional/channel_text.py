"""Provider text stored on both SQL Server and PostgreSQL."""


def sql_text(value, units):
    return (
        str(value).replace("\x00", "")
        .encode("utf-16-le", errors="replace")[: units * 2]
        .decode("utf-16-le", errors="ignore")
    )
