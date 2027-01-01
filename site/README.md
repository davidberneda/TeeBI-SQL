# Hosting the playground

Deploy only public/ to the PHP document root under teebi-sql/. Keep a private
copy of site/ including public/samples, tests/check.py and build/linux64/libTeeBISQL.so
under the directory configured by $root in query.php. Copy Restaurants.bi
and Restaurants.databi from the [sample collection](https://github.com/Steema/TeeBI/tree/master/sampledata)
into sampledata/ under that private directory. The web service needs read
access only. Use PHP 8, Python 3 and GNU timeout on Linux x64.

The multiple CSV preset expects exactly orders.csv and sales.csv in the
private sample directory. Keep the directory read-only to the web account.
Never allow uploads or symbolic links there. The PHP endpoint accepts GET
with only kind and min. The worker selects the source independently. There
is no remote URL or user-selected folder preset. Run site/test_live.py
after deployment to verify the presets and rejected parameters.

The browser sends a preset and an integer. The worker reconstructs SQL using
fixed paths and a bounded number. Never forward client SQL to the library.
Run the worker with a low-privilege account. Limit request rates and concurrent
processes at the host for public traffic. CPU, address space and wall time
limits apply per invocation. Test with python3 -I -B site/worker.py restaurants 999
from the private directory. Expect four boroughs.

The [articles](public/articles/) share the playground stylesheet and samples. Publish the contents of public/ together. The server worker and native library stay outside the document root.
