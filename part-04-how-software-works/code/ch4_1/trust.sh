# The page would never send these orders. But nobody has to use the page.
url=http://localhost:8000/rides
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Lisbon", "km": 4.2}' $url
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Lisbon", "km": 4.2, "cents": 1}' $url
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Lisbon", "km": -50}' $url
curl --silent --write-out '  %{http_code}\n' --json '{"city": "Paris", "km": 4.2}' $url
