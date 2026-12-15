# SketchUp extension fragments. Test in SketchUp before use.
# Supply ServiceClient.get and ResultLayer.draw for your service.
# Put the loader in ir_infrared.rb and extension code in ir_infrared/.
# Register once with file_loaded? and file_loaded. Use the Ruby standard library.
# Package with zip -r ir_infrared.rbz ir_infrared.rb ir_infrared/
# Install with Extension Manager. For signing see https://extensions.sketchup.com/developers.
module IRInfrared
  INCH = 0.0254
  M_PER_DEG = 6_371_000.0 * Math::PI / 180   # metres per degree on the SDK sphere

  # Model point (inches) -> metres east/north of the model origin, rotated to true north.
  def self.model_to_en(pt, north_rad)
    x, y = pt.x * INCH, pt.y * INCH
    [x * Math.cos(north_rad) - y * Math.sin(north_rad),
     x * Math.sin(north_rad) + y * Math.cos(north_rad)]
  end

  # Square of size_m around the click. Returns [polygon, corner_en].
  def self.site_polygon(click_en, size_m, origin_lat, origin_lon)
    ce, cn = click_en[0] - size_m / 2.0, click_en[1] - size_m / 2.0   # SW corner, metres
    lat0 = origin_lat + cn / M_PER_DEG                                # latitude of the corner
    ll = lambda do |e, n|                                             # [lon, lat], GeoJSON order
      [origin_lon + e / (M_PER_DEG * Math.cos(lat0 * Math::PI / 180)), origin_lat + n / M_PER_DEG]
    end
    ring = [ll.(ce, cn), ll.(ce + size_m, cn), ll.(ce + size_m, cn + size_m),
            ll.(ce, cn + size_m), ll.(ce, cn)]
    [{ "type" => "Polygon", "coordinates" => [ring] }, [ce, cn]]
  end

  # One face -> flat coordinates and indices in the run frame (metres).
  def self.face_arrays(face, transform, north_rad, corner_en, ground_z_m)
    tm = face.mesh(4)
    coords = []
    (1..tm.count_points).each do |i|
      pt = transform * tm.point_at(i)
      e, n = model_to_en(pt, north_rad)
      coords.push((e - corner_en[0]).round(3), (n - corner_en[1]).round(3),
                  (pt.z * INCH - ground_z_m).round(3))
    end
    indices = tm.polygons.flatten.map { |i| i.abs - 1 }   # 1-based, signed -> 0-based
    [coords, indices]
  end

  def self.watch(run_id)
    timer = UI.start_timer(1.5, true) do
      status = ServiceClient.get("/runs/#{run_id}")
      Sketchup.status_text = "Infrared: #{status['jobs_done']}/#{status['jobs_total']} jobs"
      case status["status"]
      when "done"   then UI.stop_timer(timer); ResultLayer.draw(run_id)
      when "failed" then UI.stop_timer(timer); UI.messagebox("Infrared: #{status['error']}")
      end
    rescue StandardError => e
      UI.stop_timer(timer)
      UI.messagebox("Infrared service not reachable: #{e.message}")
    end
  end

  def self.draw(png_path, width_m, height_m, corner_en, north_rad, ground_z_m, name)
    model = Sketchup.active_model
    model.start_operation("Infrared result", true)
    # Run-frame metres -> model point (inches): undo the north rotation, add the corner.
    to_model = lambda do |x, y|
      e, n = corner_en[0] + x, corner_en[1] + y
      mx = e * Math.cos(north_rad) + n * Math.sin(north_rad)
      my = -e * Math.sin(north_rad) + n * Math.cos(north_rad)
      Geom::Point3d.new(mx / INCH, my / INCH, ground_z_m / INCH + 4)   # 0.1 m above the ground
    end
    sw, se, ne, nw = to_model.(0, 0), to_model.(width_m, 0), to_model.(width_m, height_m), to_model.(0, height_m)
    group = model.active_entities.add_group
    group.name = "Infrared: #{name}"
    face = group.entities.add_face(sw, se, ne, nw)
    face.reverse! if face.normal.z < 0
    mat = model.materials.add("Infrared #{name}")
    mat.texture = png_path
    # Pin the image corners to the face corners: PNG bottom-left = south-west.
    face.position_material(mat, [sw, [0, 0], se, [1, 0], ne, [1, 1], nw, [0, 1]], true)
    model.commit_operation
  end
end
