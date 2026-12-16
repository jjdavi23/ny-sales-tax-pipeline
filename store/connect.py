import psycopg
from typing import Tuple, Any, Generator
from contextlib import contextmanager
from dotenv import load_dotenv
import os


# this code will run when this file(connect.py) gets imported
load_dotenv(verbose = True)

# an environment variable is an operating system variable loaded into RAM
db_url = os.environ.get("DATABASE_URL")


# stop right away if .env is missing, instead of failing later when we query
if db_url is None:
    raise ValueError("DATABASE_URL not set!")


@contextmanager # called a decorator in python
def connect() -> Generator[Any, Any, Any]:

    # set conn first so finally can check it even if the connection fails
    conn = None
    try:
        # connect to database
        conn = psycopg.connect(conninfo=db_url)
        yield conn # the code inside the "with" block runs here
    except psycopg.Connection.Error as err:
        print(err)
        raise # rethrows the exception to whoever called connect
    finally:
        # always close it. We never commit here, so anything uncommitted is undone
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    print("This file is not supposed to run directly. Only imported")