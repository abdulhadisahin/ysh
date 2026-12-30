-- Pandoc filter for the Word manuals: tables use the whole page width and each column gets room by its text.
-- Without it every column has the same width and long explanations run down the page in a thin strip.
local function longest(cell)
  local text = pandoc.utils.stringify(cell.contents)
  return math.min(utf8.len(text) or #text, 90)
end

function Table(tbl)
  local widths, count = {}, #tbl.colspecs
  for i = 1, count do widths[i] = 6 end
  local function read(rows)
    for _, row in ipairs(rows) do
      for i, cell in ipairs(row.cells) do
        if i <= count then widths[i] = math.max(widths[i], longest(cell)) end
      end
    end
  end
  read(tbl.head.rows)
  for _, body in ipairs(tbl.bodies) do read(body.body) end
  local total = 0
  for i = 1, count do widths[i] = math.max(widths[i], 22); total = total + widths[i] end
  for i = 1, count do tbl.colspecs[i] = { tbl.colspecs[i][1], widths[i] / total } end
  return tbl
end
